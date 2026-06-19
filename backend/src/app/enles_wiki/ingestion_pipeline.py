import hashlib
import json
import logging
import os
import time
import uuid
from pathlib import Path

from config import ApplicationConfig
from constants.ingestion import (
    ALLOWED_VECTOR_METADATA_FIELDS,
    CONTENT_MAX_LENGTH,
    LANGUAGE_EXTENSION_MAP,
)
from libs.result import Result, Return, Error, Err
from src.adapters.enles_wiki.embedding.openai_provider import OpenAIProvider
from src.adapters.enles_wiki.indexers.factory import IndexerFactory
from src.adapters.enles_wiki.project_detector import ProjectDetector as _ProjectDetector
from src.adapters.storage.neo4j import Neo4jStorage
from src.adapters.storage.qdrant import QdrantStorage
from src.domain import Repo
from src.domain.models import RepoStatus
from src.adapters.enles_wiki.indexers.metadata_builder import build_semantic_metadata
from src.dependencies import (
    get_github_service,
    get_progress_service,
    get_file_scanner,
    get_project_detector,
)

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Deterministic ingestion pipeline - NO LangGraph agent.

    Separates ingestion from agent layer following the principle:
    - Ingestion = deterministic (code)
    - Agent = reasoning (AI)

    Supports symbol-level diffing for incremental indexing:
    only re-indexes changed symbols, not entire files.
    """

    def __init__(self, config: ApplicationConfig):
        self._config = config
        self._embedding_provider = OpenAIProvider(config.embedding)
        self._graph_storage = Neo4jStorage(config.neo4j)
        self._vector_storage = QdrantStorage(config.qdrant)
        self._indexers = IndexerFactory.create_all_indexers(llm_config=config.llm)
        self._lang_indexer_map: dict[str, object | None] = {}
        self._github_service = get_github_service()
        self._progress_service = get_progress_service()
        self._file_scanner = get_file_scanner()

    async def aclose(self) -> None:
        """Close async clients (embedding) before the task's event loop ends."""
        try:
            await self._embedding_provider.close()
        except Exception as e:
            logger.debug(f"Embedding provider close failed: {e}")

    async def execute(
        self,
        user_id: str,
        repo: Repo,
        github_token: str,
        correlation_id: str | None = None,
        incremental: bool = False,
        new_commit_hash: str | None = None,
    ) -> Result[dict, Error]:
        """Execute the ingestion pipeline.

        Args:
            user_id: The user initiating ingestion
            repo: Repository domain model
            github_token: GitHub access token
            correlation_id: Optional correlation ID for tracing
            incremental: Whether to run incremental indexing
            new_commit_hash: New commit hash for incremental diff

        Returns:
            Result containing ingestion stats dict or Error
        """
        start_time = time.time()
        stats = {"llm_calls": 0, "embedding_calls": 0, "embedded_symbols": 0}
        errors = []

        try:
            repo_full_name = self._resolve_repo_name(repo)

            await self._progress_service.update_status(repo.id, RepoStatus.cloning)
            await self._progress_service.update_phase(repo.id, "cloning")

            project_path = await self._clone_repo(
                repo_full_name, repo, github_token, new_commit_hash
            )
            if project_path is None:
                return Err(Error(message="Clone failed", code="clone_failed"))

            current_hash = await self._get_current_hash(project_path)
            if current_hash:
                new_commit_hash = current_hash

            (
                files_to_process,
                metadata_files,
                deleted_files,
            ) = await self._determine_files(
                project_path, repo, incremental, new_commit_hash
            )

            if deleted_files:
                await self._clean_nodes(repo.id, deleted_files)

            if not files_to_process and not deleted_files:
                await self._finalize_progress(repo.id, project_path, new_commit_hash)
                return Return.ok(
                    {
                        "status": "completed",
                        "total_files": 0,
                        "processed_files": 0,
                        "errors": [],
                        "project_fingerprint": None,
                    }
                )

            # Check if repo contains any supported language files
            supported = self._check_supported_languages(files_to_process)
            if not supported["has_supported"]:
                logger.warning(
                    f"Repo contains no supported language files. "
                    f"Detected: {supported['detected_extensions']}, "
                    f"Supported: {supported['supported_extensions']}"
                )
                await self._finalize_progress(repo.id, project_path, new_commit_hash)
                return Err(
                    Error(
                        code="unsupported_language",
                        message=(
                            f"Repository contains no supported language files. "
                            f"Supported: {', '.join(sorted(supported['supported_extensions']))}. "
                            f"Detected: {', '.join(sorted(supported['detected_extensions'])) or 'none'}."
                        ),
                    )
                )

            total_files = len(files_to_process)
            await self._progress_service.initialize_progress(repo.id, total_files)

            await self._progress_service.update_status(repo.id, RepoStatus.scanning)
            await self._progress_service.update_phase(repo.id, "scanning")

            fingerprint = await self._detect_project(
                project_path, metadata_files, files_to_process
            )
            language = fingerprint.get("primary_language", "")

            try:
                await self._progress_service.update_fingerprint(repo.id, fingerprint)
            except Exception as e:
                logger.error(f"Failed to persist fingerprint: {e}")

            await self._progress_service.update_status(repo.id, RepoStatus.processing)
            await self._progress_service.update_phase(repo.id, "indexing")

            processed_files = 0
            total_symbols_indexed = 0
            total_symbols_skipped = 0
            batch_size = self._config.indexing.batch_size

            try:
                await self._graph_storage.execute_write_query(
                    "MATCH (n:module_summary {project_id: $project_id}) DETACH DELETE n",
                    {"project_id": repo.id},
                )
            except Exception:
                pass

            while files_to_process:
                batch = files_to_process[:batch_size]
                files_to_process = files_to_process[batch_size:]

                if incremental:
                    (
                        parsed_symbols,
                        skipped,
                        llm_calls,
                    ) = await self._parse_batch_incremental(
                        batch, project_path, repo.id, language
                    )
                    total_symbols_skipped += skipped
                else:
                    parsed_symbols, llm_calls = await self._parse_batch(
                        batch, project_path, repo.id, language
                    )
                stats["llm_calls"] += llm_calls

                if parsed_symbols:
                    (
                        embeddings,
                        emb_calls,
                        emb_count,
                        file_summaries,
                    ) = await self._generate_embeddings(parsed_symbols, repo.id)
                    stats["embedding_calls"] += emb_calls
                    stats["embedded_symbols"] += emb_count

                    await self._write_index(
                        parsed_symbols, embeddings, repo.id, file_summaries
                    )

                total_symbols_indexed += len(parsed_symbols)
                processed_files += len(batch)
                progress = (
                    15 + (processed_files / total_files * 85)
                    if total_files > 0
                    else 100
                )
                try:
                    await self._progress_service.update_progress(
                        repo.id, int(progress), 100
                    )
                except Exception as e:
                    logger.error(f"Failed to persist progress: {e}")

                logger.info(
                    f"Batch done: {processed_files}/{total_files} files. Remaining: {len(files_to_process)}"
                )

            await self._build_relationships(repo.id)
            await self._store_metadata_files(repo.id, project_path)
            await self._finalize_progress(repo.id, project_path, new_commit_hash)

            # Trigger wiki doc generation
            try:
                await self._trigger_wiki_docs(
                    repo.id, repo_name=repo.name or "", local_path=repo.local_path or ""
                )
            except Exception as e:
                logger.warning(f"Failed to trigger wiki doc generation: {e}")

            duration = time.time() - start_time
            logger.info(f"===== INGESTION STATS =====")
            logger.info(f"Duration: {duration:.2f}s")
            logger.info(f"Files: {processed_files}/{total_files}")
            logger.info(f"Symbols indexed: {total_symbols_indexed}")
            logger.info(f"Symbols skipped (unchanged): {total_symbols_skipped}")
            logger.info(f"LLM Metadata Calls: {stats['llm_calls']}")
            logger.info(f"Embedding API Calls: {stats['embedding_calls']}")
            logger.info(f"Symbols Embedded: {stats['embedded_symbols']}")
            logger.info(f"===========================")

            return Return.ok(
                {
                    "status": "completed",
                    "total_files": total_files,
                    "processed_files": processed_files,
                    "errors": errors,
                    "project_fingerprint": fingerprint,
                    "symbols_indexed": total_symbols_indexed,
                    "symbols_skipped": total_symbols_skipped,
                }
            )

        except Exception as e:
            logger.error(f"Ingestion pipeline failed: {e}")
            try:
                await self._progress_service.mark_failed(repo.id, str(e))
            except Exception as e2:
                logger.error(f"Failed to mark failed status: {e2}")
            return Err(Error(message=str(e), code="ingestion_execution_error"))

    async def phase1_setup(
        self,
        user_id: str,
        repo: Repo,
        github_token: str,
        incremental: bool = False,
        new_commit_hash: str | None = None,
    ) -> Result[dict, Error]:
        """
        Phase 1: Clone, scan files, detect project.

        Returns phase1_result dict with batches for parallel processing,
        or an Error if the pipeline cannot proceed.

        The caller should distribute batches to parallel workers,
        then call phase3_finalize after all batches complete.
        """
        start_time = time.time()

        try:
            repo_full_name = self._resolve_repo_name(repo)

            await self._progress_service.update_status(repo.id, RepoStatus.cloning)
            await self._progress_service.update_phase(repo.id, "cloning")

            project_path = await self._clone_repo(
                repo_full_name, repo, github_token, new_commit_hash
            )
            if project_path is None:
                return Err(Error(message="Clone failed", code="clone_failed"))

            current_hash = await self._get_current_hash(project_path)
            if current_hash:
                new_commit_hash = current_hash

            (
                files_to_process,
                metadata_files,
                deleted_files,
            ) = await self._determine_files(
                project_path, repo, incremental, new_commit_hash
            )

            if deleted_files:
                await self._clean_nodes(repo.id, deleted_files)

            if not files_to_process and not deleted_files:
                await self._finalize_progress(repo.id, project_path, new_commit_hash)
                return Return.ok(
                    {
                        "status": "completed",
                        "total_files": 0,
                        "processed_files": 0,
                        "errors": [],
                        "project_fingerprint": None,
                        "batches": [],
                    }
                )

            supported = self._check_supported_languages(files_to_process)
            if not supported["has_supported"]:
                logger.warning(
                    f"Repo contains no supported language files. "
                    f"Detected: {supported['detected_extensions']}, "
                    f"Supported: {supported['supported_extensions']}"
                )
                await self._finalize_progress(repo.id, project_path, new_commit_hash)
                return Err(
                    Error(
                        code="unsupported_language",
                        message=(
                            f"Repository contains no supported language files. "
                            f"Supported: {', '.join(sorted(supported['supported_extensions']))}. "
                            f"Detected: {', '.join(sorted(supported['detected_extensions'])) or 'none'}."
                        ),
                    )
                )

            total_files = len(files_to_process)
            await self._progress_service.initialize_progress(repo.id, total_files)

            await self._progress_service.update_status(repo.id, RepoStatus.scanning)
            await self._progress_service.update_phase(repo.id, "scanning")

            fingerprint = await self._detect_project(
                project_path, metadata_files, files_to_process
            )
            language = fingerprint.get("primary_language", "")

            try:
                await self._progress_service.update_fingerprint(repo.id, fingerprint)
            except Exception as e:
                logger.error(f"Failed to persist fingerprint: {e}")

            await self._progress_service.update_status(repo.id, RepoStatus.processing)
            await self._progress_service.update_phase(repo.id, "indexing")

            try:
                await self._graph_storage.execute_write_query(
                    "MATCH (n:module_summary {project_id: $project_id}) DETACH DELETE n",
                    {"project_id": repo.id},
                )
            except Exception:
                pass

            batch_size = self._config.indexing.batch_size
            batches = [
                files_to_process[i : i + batch_size]
                for i in range(0, len(files_to_process), batch_size)
            ]

            duration = time.time() - start_time
            logger.info(
                f"Phase 1 complete: {len(batches)} batches, "
                f"{total_files} files, {duration:.2f}s"
            )

            return Return.ok(
                {
                    "repo_id": repo.id,
                    "project_path": project_path,
                    "batches": batches,
                    "total_files": total_files,
                    "language": language,
                    "fingerprint": fingerprint,
                    "commit_hash": new_commit_hash,
                    "incremental": incremental,
                    "repo_name": repo.name or "",
                    "metadata_files": metadata_files,
                    "phase1_duration": duration,
                }
            )

        except Exception as e:
            logger.error(f"Ingestion phase 1 failed: {e}")
            try:
                await self._progress_service.mark_failed(repo.id, str(e))
            except Exception as e2:
                logger.error(f"Failed to mark failed status: {e2}")
            return Err(Error(message=str(e), code="phase1_error"))

    async def process_batch(
        self,
        batch_files: list[str],
        project_path: str,
        repo_id: str,
        language: str,
        incremental: bool = False,
        new_commit_hash: str | None = None,
    ) -> dict:
        """
        Process a single batch: parse symbols, generate embeddings, write to index.

        Designed to be called in parallel across multiple workers/tasks.
        Each batch operates on a disjoint set of files, so writes are independent.

        Args:
            batch_files: File paths to process in this batch
            project_path: Local clone path
            repo_id: Repository identifier (for DB writes + progress)
            language: Primary language detected from project
            incremental: Whether to diff against existing symbols
            new_commit_hash: Commit hash for incremental diff

        Returns:
            Dict with stats: symbols_indexed, llm_calls, embedding_calls, embedded_symbols
        """
        stats = {"llm_calls": 0, "embedding_calls": 0, "embedded_symbols": 0}
        batch_start = time.time()

        try:
            if incremental:
                parsed_symbols, skipped, llm_calls = await self._parse_batch_incremental(
                    batch_files, project_path, repo_id, language
                )
            else:
                parsed_symbols, llm_calls = await self._parse_batch(
                    batch_files, project_path, repo_id, language
                )
            stats["llm_calls"] = llm_calls

            if parsed_symbols:
                (
                    embeddings,
                    emb_calls,
                    emb_count,
                    file_summaries,
                ) = await self._generate_embeddings(parsed_symbols, repo_id)
                stats["embedding_calls"] = emb_calls
                stats["embedded_symbols"] = emb_count

                await self._write_index(
                    parsed_symbols, embeddings, repo_id, file_summaries
                )

            logger.info(
                f"Batch processed: {len(parsed_symbols)} symbols, "
                f"{stats['llm_calls']} LLM calls, {stats['embedding_calls']} embedding calls, "
                f"{time.time() - batch_start:.2f}s"
            )

        except Exception as e:
            logger.error(f"Batch processing failed: {e}")
            raise

        return {
            "symbols_indexed": len(parsed_symbols),
            **stats,
        }

    async def phase3_finalize(
        self,
        repo_id: str,
        project_path: str,
        commit_hash: str | None,
        repo_name: str = "",
    ):
        """
        Phase 3: Build relationships, store metadata, finalize status, trigger wiki.

        Must run AFTER all parallel batch tasks complete.
        Reuses the same IngestionPipeline instance for Neo4j/Qdrant connections.
        """
        logger.info(f"Phase 3: Finalizing ingestion for repo {repo_id}")
        phase3_start = time.time()

        try:
            await self._progress_service.update_phase(repo_id, "finalizing")
            await self._build_relationships(repo_id)
            await self._store_metadata_files(repo_id, project_path)

            # Determine whether wiki generation will follow so we can keep the
            # frontend SSE connection alive until the entire pipeline is done.
            wiki_will_follow = await self._should_trigger_wiki(repo_id)
            await self._finalize_progress(
                repo_id, project_path, commit_hash, wiki_follows=wiki_will_follow
            )

            if wiki_will_follow:
                try:
                    await self._trigger_wiki_docs(
                        repo_id, repo_name=repo_name, local_path=project_path
                    )
                except Exception as e:
                    logger.warning(f"Failed to trigger wiki doc generation: {e}")
                    # Fall back: emit complete so FE doesn't hang indefinitely
                    try:
                        await self._progress_service.finalize_wiki_phase(repo_id)
                    except Exception:
                        pass

            logger.info(f"Phase 3 complete for repo {repo_id} in {time.time() - phase3_start:.2f}s")

        except Exception as e:
            logger.error(f"Ingestion phase 3 failed: {e}")
            try:
                await self._progress_service.mark_failed(repo_id, str(e))
            except Exception as e2:
                logger.error(f"Failed to mark failed status: {e2}")
            raise

    def _resolve_repo_name(self, repo: Repo) -> str:
        """Resolve full repo name from Repo model.

        Args:
            repo: Repository domain model

        Returns:
            Full GitHub repository name (owner/repo)
        """
        repo_full_name = repo.name
        if repo.git_url and "github.com" in repo.git_url:
            try:
                parts = (
                    repo.git_url.split("github.com")[-1].lstrip("/:").split(".git")[0]
                )
                if "/" in parts:
                    return parts
            except Exception as e:
                logger.warning(f"Failed to parse git_url {repo.git_url}: {e}")
        return repo_full_name

    async def _clone_repo(
        self,
        repo_full_name: str,
        repo: Repo,
        github_token: str,
        new_commit_hash: str | None,
    ) -> str | None:
        """Clone or fetch the repository.

        Args:
            repo_full_name: GitHub repo full name
            repo: Repository model
            github_token: Access token
            new_commit_hash: Target commit hash

        Returns:
            Local project path or None on failure
        """
        sync_result = await self._github_service.clone(
            token=github_token,
            repo_full_name=repo_full_name,
            branch=repo.default_branch,
        )
        if sync_result.is_err():
            logger.error(f"Clone failed: {sync_result.err_value.message}")
            return None
        return sync_result.ok_value

    def _check_supported_languages(self, files: list[str]) -> dict:
        """Check if any files match registered language plugins.

        Args:
            files: List of relative file paths

        Returns:
            Dict with 'has_supported' bool, 'detected_extensions', 'supported_extensions'
        """
        from src.adapters.enles_wiki.languages import get_all_supported_extensions

        ext_to_plugin = get_all_supported_extensions()
        supported_extensions = set(ext_to_plugin.keys())

        detected_extensions = set()
        for f in files:
            _, ext = os.path.splitext(f)
            if ext:
                detected_extensions.add(ext.lower())

        has_supported = bool(detected_extensions & supported_extensions)

        return {
            "has_supported": has_supported,
            "detected_extensions": detected_extensions,
            "supported_extensions": supported_extensions,
        }

    async def _get_current_hash(self, project_path: str) -> str | None:
        """Get current commit hash of the local repo.

        Args:
            project_path: Local path to cloned repo

        Returns:
            Commit hash string or None
        """
        hash_result = await self._github_service.get_current_hash(project_path)
        if hash_result.is_ok():
            return hash_result.ok_value
        return None

    async def _determine_files(
        self,
        project_path: str,
        repo: Repo,
        incremental: bool,
        new_commit_hash: str | None,
    ) -> tuple[list[str], list[str], list[str]]:
        """Determine which files to process and which to delete.

        Args:
            project_path: Local repo path
            repo: Repository model
            incremental: Whether incremental mode
            new_commit_hash: New commit hash

        Returns:
            Tuple of (files_to_process, metadata_files, deleted_files)
        """
        old_commit_hash = repo.last_commit_hash
        metadata_files = self._file_scanner.scan_metadata(project_path)
        deleted_files = []

        if incremental and old_commit_hash:
            if old_commit_hash == new_commit_hash:
                logger.info(
                    f"No changes detected (commit {new_commit_hash}). Skipping."
                )
                return [], metadata_files, []

            logger.info(f"Incremental: {old_commit_hash} -> {new_commit_hash}")
            diff_result = await self._github_service.get_diff(
                project_path, old_commit_hash, new_commit_hash
            )

            if diff_result.is_ok():
                modified_files, diff_deleted_files = diff_result.ok_value
                deleted_files = diff_deleted_files

                valid_extensions = set()
                for ext_list in LANGUAGE_EXTENSION_MAP.values():
                    valid_extensions.update(ext_list)

                files_to_process = [
                    f
                    for f in modified_files
                    if any(f.endswith(ext) for ext in valid_extensions)
                ]

                deleted_files = [
                    f
                    for f in deleted_files
                    if any(f.endswith(ext) for ext in valid_extensions)
                ]

                threshold = getattr(self._config.indexing, "incremental_threshold", 100)
                if len(files_to_process) > threshold:
                    logger.warning(
                        f"Too many changed files ({len(files_to_process)} > {threshold}). "
                        f"Falling back to full indexing."
                    )
                    files_to_process = self._file_scanner.scan(
                        project_path, self._config.indexing.supported_languages
                    )
                    deleted_files = []

                logger.info(
                    f"Incremental: {len(modified_files)} changed, "
                    f"{len(files_to_process)} to process, {len(deleted_files)} deleted."
                )
                return files_to_process, metadata_files, deleted_files
            else:
                logger.warning(
                    f"Diff failed, falling back to full: {diff_result.err_value.message}"
                )

        logger.info("Performing Full Ingestion")
        files_to_process = self._file_scanner.scan(
            project_path, self._config.indexing.supported_languages
        )
        return files_to_process, metadata_files, []

    async def _fetch_existing_symbols(
        self, project_id: str, file_paths: list[str]
    ) -> dict[str, dict]:
        """Fetch existing symbols from Neo4j for the given files.

        Args:
            project_id: Project identifier
            file_paths: List of file paths to query

        Returns:
            Dict mapping symbol_id -> symbol properties
        """
        if not file_paths:
            return {}

        existing = {}
        try:
            cypher = """
            MATCH (n)
            WHERE n.project_id = $project_id AND n.file_path IN $file_paths
            AND n.type <> 'module_summary'
            RETURN n.id as id, n.name as name, n.file_path as file_path,
                   n.start_line as start_line, n.end_line as end_line,
                   n.content as content, n.type as type,
                   n.calls as calls, n.imports as imports,
                   n.decorators as decorators, n.parameters as parameters,
                   n.return_type as return_type, n.parent_context as parent_context,
                   n.docstring as docstring
            """
            results = await self._graph_storage.query(
                cypher, {"project_id": project_id, "file_paths": file_paths}
            )
            for row in results:
                symbol_id = row.get("id", "")
                if symbol_id:
                    existing[symbol_id] = row
        except Exception as e:
            logger.error(f"Failed to fetch existing symbols: {e}")

        return existing

    @staticmethod
    def _compute_symbol_hash(symbol: dict) -> str:
        """Compute a hash of all symbol fields that affect indexing.

        Compares content, decorators, parameters, return_type,
        imports, docstring, parent_context, calls - everything
        that should trigger a re-index if changed.

        Args:
            symbol: Symbol dict with various fields

        Returns:
            SHA256 hex digest string
        """
        hash_parts = [
            symbol.get("content", ""),
            symbol.get("docstring", ""),
            str(symbol.get("decorators", "")),
            str(symbol.get("parameters", "")),
            str(symbol.get("return_type", "")),
            str(symbol.get("parent_context", "")),
            symbol.get("name", ""),
            str(symbol.get("start_line", "")),
            str(symbol.get("end_line", "")),
        ]

        for field in ["calls", "imports"]:
            val = symbol.get(field, [])
            if isinstance(val, list):
                hash_parts.append(json.dumps(sorted(str(v) for v in val)))
            else:
                hash_parts.append(str(val))

        combined = "|".join(hash_parts)
        return hashlib.sha256(combined.encode("utf-8")).hexdigest()

    def _diff_symbols(
        self,
        old_symbols: dict[str, dict],
        new_symbols: list[dict],
    ) -> tuple[list[dict], list[str]]:
        """Compare old vs new symbols using full hash comparison.

        Computes SHA256 hash of ALL symbol fields (content, decorators,
        parameters, imports, docstring, calls, etc.) to ensure no
        change is missed. Any field change triggers a re-index.

        Args:
            old_symbols: Dict of existing symbol_id -> properties from Neo4j
            new_symbols: List of newly parsed symbols from Tree-sitter

        Returns:
            Tuple of (changed_or_new_symbols, removed_symbol_ids)
        """
        changed = []
        matched_old_ids = set()

        old_by_name: dict[str, list[tuple[str, dict]]] = {}
        for sid, props in old_symbols.items():
            name = props.get("name", "")
            if name:
                old_by_name.setdefault(name, []).append((sid, props))

        for new_sym in new_symbols:
            name = new_sym.get("name", "")
            candidates = old_by_name.get(name, [])

            found_match = False
            for old_id, old_props in candidates:
                if old_id in matched_old_ids:
                    continue

                old_start = old_props.get("start_line")
                new_start = new_sym.get("start_line")
                if (
                    old_start
                    and new_start
                    and abs(int(old_start) - int(new_start)) > 50
                ):
                    continue

                matched_old_ids.add(old_id)
                found_match = True

                old_hash = self._compute_symbol_hash(old_props)
                new_hash = self._compute_symbol_hash(new_sym)

                if old_hash != new_hash:
                    logger.debug(
                        f"Symbol changed: {name} "
                        f"(old_hash={old_hash[:8]}.. new_hash={new_hash[:8]}..)"
                    )
                    changed.append(new_sym)
                break

            if not found_match:
                changed.append(new_sym)

        removed_ids = [sid for sid in old_symbols if sid not in matched_old_ids]

        return changed, removed_ids

    async def _delete_symbols(self, project_id: str, symbol_ids: list[str]):
        """Delete specific symbols from Neo4j and Qdrant in batch.

        Args:
            project_id: Project identifier
            symbol_ids: List of symbol IDs to delete
        """
        if not symbol_ids:
            return

        try:
            await self._graph_storage.delete_nodes_batch(symbol_ids)
        except Exception as e:
            logger.error(f"Failed to batch delete symbols from Neo4j: {e}")

        try:
            collection_name = f"repo_{project_id}"
            point_ids = [str(uuid.uuid5(uuid.NAMESPACE_DNS, sid)) for sid in symbol_ids]
            from qdrant_client.http.models import PointIdsList

            await self._vector_storage.delete_by_point_ids(collection_name, point_ids)
        except Exception as e:
            logger.error(f"Failed to batch delete vectors from Qdrant: {e}")

        logger.info(f"Deleted {len(symbol_ids)} removed symbols")

    async def _parse_batch_incremental(
        self,
        batch: list[str],
        project_path: str,
        project_id: str,
        language: str,
    ) -> tuple[list[dict], int, int]:
        """Parse a batch with symbol-level diffing for incremental indexing.

        Only re-indexes symbols that have actually changed, skipping
        unchanged symbols to save LLM and embedding costs.

        Args:
            batch: List of file paths to process
            project_path: Root path of the project
            project_id: Project identifier
            language: Primary language of the project

        Returns:
            Tuple of (changed_symbols, skipped_count, llm_call_count)
        """
        existing_symbols = await self._fetch_existing_symbols(project_id, batch)

        all_new_symbols = []
        for file_path in batch:
            file_language = self._file_scanner.get_language(file_path, language)
            indexer = await self._get_indexer_for_language(file_language)
            if indexer:
                full_path = os.path.join(project_path, file_path)
                extract_res = await indexer.extract_symbols(
                    full_path, project_id, project_root=project_path
                )
                if extract_res.is_ok():
                    for s in extract_res.unwrap():
                        s["_file_path_rel"] = file_path
                        all_new_symbols.append(s)

        changed_symbols, removed_ids = self._diff_symbols(
            existing_symbols, all_new_symbols
        )
        skipped = len(all_new_symbols) - len(changed_symbols)

        if removed_ids:
            await self._delete_symbols(project_id, removed_ids)

        logger.info(
            f"Symbol diff: {len(all_new_symbols)} total, "
            f"{len(changed_symbols)} changed, {skipped} unchanged, "
            f"{len(removed_ids)} removed"
        )

        if not changed_symbols:
            return [], skipped, 0

        parsed_symbols = []
        symbols_needing_metadata = []
        llm_call_count = 0

        for s in changed_symbols:
            file_path = s.get("_file_path_rel", "")
            indexer = await self._get_indexer_for_language(
                self._file_scanner.get_language(file_path, language)
            )
            if not indexer:
                continue
            if s.get("_needs_llm"):
                symbols_needing_metadata.append((s, indexer, file_path))
            else:
                full_path = os.path.join(project_path, file_path)
                indexed_s = indexer.build_symbol_entry(
                    s,
                    s.get("docstring", ""),
                    build_semantic_metadata(s, rule_metadata=s.get("_rule_metadata")),
                    project_id,
                    full_path,
                    project_root=project_path,
                )
                parsed_symbols.append(indexed_s)

        generator = self._get_generator()
        if generator and symbols_needing_metadata:
            gen_batch_size = self._config.llm.batch_size

            for i in range(0, len(symbols_needing_metadata), gen_batch_size):
                batch_items = symbols_needing_metadata[i : i + gen_batch_size]

                batch_facts = []
                batch_code = []
                batch_docs = []
                for s, indexer, fp in batch_items:
                    full_path = os.path.join(project_path, fp)
                    batch_facts.append(
                        indexer.create_facts(s, full_path, project_root=project_path)
                    )
                    batch_code.append(s.get("content", ""))
                    batch_docs.append(s.get("docstring", ""))

                results = await generator.generate_batch(
                    batch_facts, batch_code, batch_docs
                )
                llm_call_count += 1

                if results.is_ok():
                    generated_items = results.unwrap()
                    for (s, indexer, fp), (gen_doc, meta) in zip(
                        batch_items, generated_items
                    ):
                        final_doc = (
                            gen_doc
                            if (gen_doc and not s.get("docstring"))
                            else s.get("docstring", "")
                        )
                        full_path = os.path.join(project_path, fp)
                        parsed_symbols.append(
                            indexer.build_symbol_entry(
                                s,
                                final_doc,
                                meta,
                                project_id,
                                full_path,
                                project_root=project_path,
                            )
                        )
                else:
                    for s, indexer, fp in batch_items:
                        full_path = os.path.join(project_path, fp)
                        parsed_symbols.append(
                            indexer.build_symbol_entry(
                                s,
                                s.get("docstring", ""),
                                build_semantic_metadata(
                                    s, rule_metadata=s.get("_rule_metadata")
                                ),
                                project_id,
                                full_path,
                                project_root=project_path,
                            )
                        )
        elif symbols_needing_metadata:
            for s, indexer, fp in symbols_needing_metadata:
                full_path = os.path.join(project_path, fp)
                parsed_symbols.append(
                    indexer.build_symbol_entry(
                        s,
                        s.get("docstring", ""),
                        build_semantic_metadata(
                            s, rule_metadata=s.get("_rule_metadata")
                        ),
                        project_id,
                        full_path,
                        project_root=project_path,
                    )
                )

        logger.info(
            f"Incremental parse: {len(parsed_symbols)} to index, {skipped} skipped, {llm_call_count} LLM calls"
        )
        return parsed_symbols, skipped, llm_call_count

    async def _detect_project(
        self,
        project_path: str,
        metadata_files: list[str],
        source_files: list[str] | None = None,
    ) -> dict:
        """Detect project type and frameworks.

        Args:
            project_path: Local repo path
            metadata_files: List of config/metadata files
            source_files: List of source code files for extension-based detection

        Returns:
            Project fingerprint dict
        """
        detector = get_project_detector()
        fingerprint = detector.detect_from_file_list(
            file_list=metadata_files,
            project_path=project_path,
            source_files=source_files,
        )
        return {
            "languages": fingerprint.languages,
            "frameworks": fingerprint.frameworks,
            "libraries": fingerprint.libraries[:20],
            "patterns": fingerprint.patterns,
            "primary_language": fingerprint.primary_language,
            "build_tools": fingerprint.build_tools,
            "package_managers": fingerprint.package_managers,
            "entry_points": fingerprint.entry_points,
            "scripts": fingerprint.scripts,
            "context_string": fingerprint.to_context_string(),
            "notes": fingerprint.notes,
        }

    async def _get_indexer_for_language(self, language: str):
        """Get cached indexer for a language, resolving once then cached.

        Args:
            language: Programming language name

        Returns:
            Matching Indexer instance or None
        """
        if language in self._lang_indexer_map:
            return self._lang_indexer_map[language]

        for indexer in self._indexers:
            support_result = await indexer.support_language(language)
            if support_result.is_ok() and support_result.unwrap():
                self._lang_indexer_map[language] = indexer
                return indexer

        self._lang_indexer_map[language] = None
        return None

    async def _parse_batch(
        self,
        batch: list[str],
        project_path: str,
        project_id: str,
        language: str,
    ) -> tuple[list[dict], int]:
        """Parse a batch of files (full indexing mode).

        Args:
            batch: List of file paths to process
            project_path: Root path of the project
            project_id: Project identifier
            language: Primary language of the project

        Returns:
            Tuple of (parsed_symbols, llm_call_count)
        """
        parsed_symbols = []
        symbols_needing_metadata = []
        llm_call_count = 0

        for file_path in batch:
            file_language = self._file_scanner.get_language(file_path, language)
            indexer = await self._get_indexer_for_language(file_language)
            if indexer:
                full_path = os.path.join(project_path, file_path)
                extract_res = await indexer.extract_symbols(
                    full_path, project_id, project_root=project_path
                )
                if extract_res.is_ok():
                    file_symbols = extract_res.unwrap()
                    for s in file_symbols:
                        if s.get("_needs_llm"):
                            symbols_needing_metadata.append((s, indexer, file_path))
                        else:
                            indexed_s = indexer.build_symbol_entry(
                                s,
                                s.get("docstring", ""),
                                build_semantic_metadata(
                                    s, rule_metadata=s.get("_rule_metadata")
                                ),
                                project_id,
                                full_path,
                                project_root=project_path,
                            )
                            parsed_symbols.append(indexed_s)

        generator = self._get_generator()
        if generator and symbols_needing_metadata:
            batch_size = self._config.llm.batch_size

            for i in range(0, len(symbols_needing_metadata), batch_size):
                batch_items = symbols_needing_metadata[i : i + batch_size]

                batch_facts = []
                batch_code = []
                batch_docs = []
                for s, indexer, fp in batch_items:
                    full_path = os.path.join(project_path, fp)
                    batch_facts.append(
                        indexer.create_facts(s, full_path, project_root=project_path)
                    )
                    batch_code.append(s.get("content", ""))
                    batch_docs.append(s.get("docstring", ""))

                results = await generator.generate_batch(
                    batch_facts, batch_code, batch_docs
                )
                llm_call_count += 1

                if results.is_ok():
                    generated_items = results.unwrap()
                    for (s, indexer, fp), (gen_doc, meta) in zip(
                        batch_items, generated_items
                    ):
                        final_doc = (
                            gen_doc
                            if (gen_doc and not s.get("docstring"))
                            else s.get("docstring", "")
                        )
                        full_path = os.path.join(project_path, fp)
                        parsed_symbols.append(
                            indexer.build_symbol_entry(
                                s,
                                final_doc,
                                meta,
                                project_id,
                                full_path,
                                project_root=project_path,
                            )
                        )
                else:
                    for s, indexer, fp in batch_items:
                        full_path = os.path.join(project_path, fp)
                        parsed_symbols.append(
                            indexer.build_symbol_entry(
                                s,
                                s.get("docstring", ""),
                                build_semantic_metadata(
                                    s, rule_metadata=s.get("_rule_metadata")
                                ),
                                project_id,
                                full_path,
                                project_root=project_path,
                            )
                        )
        elif symbols_needing_metadata:
            for s, indexer, fp in symbols_needing_metadata:
                full_path = os.path.join(project_path, fp)
                parsed_symbols.append(
                    indexer.build_symbol_entry(
                        s,
                        s.get("docstring", ""),
                        build_semantic_metadata(
                            s, rule_metadata=s.get("_rule_metadata")
                        ),
                        project_id,
                        full_path,
                        project_root=project_path,
                    )
                )

        logger.info(f"Parsed {len(parsed_symbols)} symbols, {llm_call_count} LLM calls")
        return parsed_symbols, llm_call_count

    async def _generate_embeddings(
        self, parsed_symbols: list[dict], project_id: str
    ) -> tuple[list[tuple[str, list[float]]], int, int, dict[str, str]]:
        """Generate embeddings for parsed symbols.

        Args:
            parsed_symbols: List of symbol dicts with content
            project_id: Project identifier

        Returns:
            Tuple of (embeddings, api_call_count, total_symbols_embedded, file_summaries)
        """
        contents = []
        symbol_ids = []

        file_summaries: dict[str, str] = {}
        for symbol in parsed_symbols:
            content = symbol.get("content", "")
            if content:
                contents.append(content)
                symbol_ids.append(symbol["id"])

                fpath = symbol.get("file_path")
                if fpath:
                    meta = symbol.get("semantic_metadata", {})
                    summary = (
                        meta.get("summary")
                        or symbol.get("docstring")
                        or symbol.get("name")
                    )
                    if summary:
                        file_summaries.setdefault(fpath, []).append(summary)

        file_summaries = {fp: "; ".join(sums) for fp, sums in file_summaries.items()}

        embeddings = []
        emb_call_count = 0
        if contents:
            batch_size = self._config.embedding.batch_size
            for i in range(0, len(contents), batch_size):
                batch_contents = contents[i : i + batch_size]
                batch_ids = symbol_ids[i : i + batch_size]
                emb_call_count += 1
                result = await self._embedding_provider.embed_documents(batch_contents)
                if result.is_ok():
                    vectors = result.ok_value
                    embeddings.extend(list(zip(batch_ids, vectors)))
                else:
                    logger.error(
                        f"Embedding failed for batch {i}: {result.err_value.message}"
                    )

        logger.info(f"Generated {len(embeddings)} embeddings")
        return embeddings, emb_call_count, len(contents), file_summaries

    async def _write_index(
        self,
        parsed_symbols: list[dict],
        embeddings: list[tuple[str, list[float]]],
        project_id: str,
        file_summaries: dict[str, str] | None = None,
    ):
        """Write parsed symbols and embeddings to Neo4j and Qdrant in batch.

        Args:
            parsed_symbols: List of symbol dicts to index
            embeddings: List of (symbol_id, vector) tuples
            project_id: Project identifier
        """
        if not parsed_symbols:
            return

        neo4j_nodes: list[tuple[str, str, dict]] = []
        for symbol in parsed_symbols:
            neo4j_safe_props = symbol.copy()
            for key, value in neo4j_safe_props.items():
                if isinstance(value, dict):
                    neo4j_safe_props[key] = json.dumps(value)
                elif isinstance(value, list):
                    if any(isinstance(x, (dict, list)) for x in value):
                        neo4j_safe_props[key] = json.dumps(value)
            neo4j_nodes.append((symbol["id"], symbol["type"], neo4j_safe_props))

        await self._graph_storage.add_nodes_batch(neo4j_nodes)

        collection_name = f"repo_{project_id}"
        await self._vector_storage.ensure_collection(
            collection_name=collection_name,
            dimension=self._config.embedding.dimension,
        )

        embedding_map = {sid: vec for sid, vec in embeddings}
        qdrant_points: list[tuple[str, list[float], dict]] = []

        for symbol in parsed_symbols:
            symbol_id = symbol["id"]
            vector = embedding_map.get(symbol_id)
            if not vector:
                continue

            point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, symbol_id))
            payload = {
                k: v for k, v in symbol.items() if k in ALLOWED_VECTOR_METADATA_FIELDS
            }
            payload["original_id"] = symbol_id
            if "content" in payload and payload["content"]:
                payload["content"] = payload["content"][:CONTENT_MAX_LENGTH]
            doc = symbol.get("docstring")
            if doc:
                payload["docstring"] = doc[:1000]
            fpath = symbol.get("file_path", "")
            if file_summaries and fpath in file_summaries:
                payload["file_summary"] = file_summaries[fpath]
            qdrant_points.append((point_id, vector, payload))

        if qdrant_points:
            await self._vector_storage.upsert_batch(collection_name, qdrant_points)

        logger.info(f"Wrote {len(parsed_symbols)} symbols to index")

    async def _build_relationships(self, project_id: str):
        logger.info(f"Building relationships for project: {project_id}")
        await self._build_calls(project_id)
        await self._build_extends(project_id)
        await self._build_defined_in(project_id)
        await self._build_contains(project_id)
        await self._build_imports(project_id)
        # File-level aggregates derived from the symbol-level edges above.
        # These give the frontend module-to-module IMPORTS / CALLS edges so
        # File nodes aren't just inert containers.
        await self._build_file_level_edges(project_id)

    async def _build_file_level_edges(self, project_id: str):
        """Aggregate symbol-level CALLS / IMPORTS to File-to-File edges."""
        try:
            res = await self._graph_storage.execute_write_query(
                """
                MATCH (sf:File {project_id: $project_id})<-[:DEFINED_IN]-(src)-[:IMPORTS]->(tgt)
                OPTIONAL MATCH (tgt)-[:DEFINED_IN]->(tf:File)
                WITH sf,
                     coalesce(
                       CASE WHEN tgt:File THEN tgt ELSE null END,
                       tf
                     ) AS target_file
                WHERE target_file IS NOT NULL
                  AND target_file.project_id = $project_id
                  AND sf <> target_file
                MERGE (sf)-[r:IMPORTS]->(target_file)
                RETURN count(r) AS rel_count
                """,
                {"project_id": project_id},
            )
            logger.info(
                f"Created {res[0].get('rel_count', 0) if res else 0} File→File IMPORTS"
            )
        except Exception as e:
            logger.error(f"Failed to build File-level IMPORTS: {e}")

        try:
            res = await self._graph_storage.execute_write_query(
                """
                MATCH (sf:File {project_id: $project_id})<-[:DEFINED_IN]-(src)-[:CALLS]->(tgt)
                OPTIONAL MATCH (tgt)-[:DEFINED_IN]->(tf:File)
                WITH sf,
                     coalesce(
                       CASE WHEN tgt:File THEN tgt ELSE null END,
                       tf
                     ) AS target_file
                WHERE target_file IS NOT NULL
                  AND target_file.project_id = $project_id
                  AND sf <> target_file
                MERGE (sf)-[r:CALLS]->(target_file)
                RETURN count(r) AS rel_count
                """,
                {"project_id": project_id},
            )
            logger.info(
                f"Created {res[0].get('rel_count', 0) if res else 0} File→File CALLS"
            )
        except Exception as e:
            logger.error(f"Failed to build File-level CALLS: {e}")

    async def _build_calls(self, project_id: str):
        try:
            # Pick a single target per (source, call_name) — name-only lookups
            # (e.g. __init__, get, run) match many same-named methods across
            # the project and otherwise produce a fan of duplicate edges.
            # Prefer the candidate in the same file as the source, otherwise
            # take the first match.
            cypher = """
            MATCH (a) WHERE a.project_id = $project_id AND a.calls IS NOT NULL
            UNWIND a.calls AS call_name
            WITH a, call_name,
                 CASE WHEN a.parent_context IS NOT NULL
                      THEN a.parent_context + '.' + call_name
                      ELSE call_name END AS resolved_name
            OPTIONAL MATCH (b1) WHERE b1.project_id = $project_id AND b1.name = resolved_name
            WITH a, call_name, collect(b1) AS b1s
            WITH a, call_name,
                 coalesce(
                   head([x IN b1s WHERE x.file_path = a.file_path]),
                   head(b1s)
                 ) AS b1
            OPTIONAL MATCH (b2) WHERE b2.project_id = $project_id AND b2.name = call_name
                AND (b2.type IN ['function_definition', 'function_declaration', 'method_definition', 'arrow_function', 'Function', 'Method'])
            WITH a, b1, collect(b2) AS b2s
            WITH a, b1,
                 coalesce(
                   head([x IN b2s WHERE x.file_path = a.file_path]),
                   head(b2s)
                 ) AS b2
            WITH a, COALESCE(b1, b2) AS target
            WHERE target IS NOT NULL AND target <> a
            MERGE (a)-[r:CALLS]->(target)
            RETURN count(r) AS rel_count
            """
            result = await self._graph_storage.execute_write_query(
                cypher, {"project_id": project_id}
            )
            rel_count = result[0].get("rel_count", 0) if result else 0
            logger.info(f"Created {rel_count} CALLS relationships")
        except Exception as e:
            logger.error(f"Failed to build CALLS relationships: {e}")

    async def _build_extends(self, project_id: str):
        try:
            cypher = """
            MATCH (a) WHERE a.project_id = $project_id AND a.base_classes IS NOT NULL
            UNWIND a.base_classes AS base_name
            WITH a, base_name
            MATCH (b) WHERE b.project_id = $project_id AND b.name = base_name
                AND (b.type IN ['class_definition', 'class_declaration', 'Class'])
            MERGE (a)-[r:EXTENDS]->(b)
            RETURN count(r) AS rel_count
            """
            result = await self._graph_storage.execute_write_query(
                cypher, {"project_id": project_id}
            )
            rel_count = result[0].get("rel_count", 0) if result else 0
            logger.info(f"Created {rel_count} EXTENDS relationships")
        except Exception as e:
            logger.error(f"Failed to build EXTENDS relationships: {e}")

    async def _build_defined_in(self, project_id: str):
        try:
            records = await self._graph_storage.query(
                "MATCH (n) WHERE n.project_id = $project_id AND n.file_path IS NOT NULL AND n.type <> 'File' "
                "RETURN n.file_path AS file_path, n.name AS name, n.docstring AS doc, n.semantic_metadata AS meta",
                {"project_id": project_id},
            )
            
            file_summaries = {}
            for r in records:
                fp = r["file_path"]
                if not fp: continue
                meta_str = r.get("meta")
                meta = {}
                if meta_str and isinstance(meta_str, str):
                    try:
                        import json
                        meta = json.loads(meta_str)
                    except:
                        pass
                summary = meta.get("summary") or r.get("doc") or r.get("name")
                if summary:
                    if fp not in file_summaries:
                        file_summaries[fp] = []
                    file_summaries[fp].append(str(summary).split('\n')[0][:100])

            file_paths = list({r["file_path"] for r in records if r.get("file_path")})

            if not file_paths:
                return

            file_nodes = []
            for fp in file_paths:
                sums = file_summaries.get(fp, [])
                if sums:
                    combined_summary = "Module containing: " + "; ".join(sums[:5])
                    if len(sums) > 5:
                        combined_summary += "..."
                else:
                    combined_summary = f"Module {fp}"

                import json
                file_nodes.append(
                    (
                        f"{project_id}_{fp}",
                        "File",
                        {
                            "name": fp,
                            "project_id": project_id,
                            "file_path": fp,
                            "chunk_type": "module",
                            "semantic_metadata": json.dumps({
                                "summary": combined_summary,
                                "layer": "module",
                                "purpose": "file"
                            }),
                        },
                    )
                )

            await self._graph_storage.add_nodes_batch(file_nodes)

            await self._graph_storage.execute_write_query(
                """
                MATCH (s), (f:File)
                WHERE s.project_id = $project_id
                AND f.project_id = $project_id
                AND s.file_path = f.file_path
                AND s.type <> 'File' AND s.type <> 'module_summary'
                MERGE (s)-[:DEFINED_IN]->(f)
                """,
                {"project_id": project_id},
            )
            logger.info(f"Created DEFINED_IN relationships for {len(file_paths)} files")
        except Exception as e:
            logger.error(f"Failed to build DEFINED_IN relationships: {e}")

    async def _build_contains(self, project_id: str):
        try:
            cypher = """
            MATCH (child) WHERE child.project_id = $project_id
            AND child.parent_context IS NOT NULL
            MATCH (parent) WHERE parent.project_id = $project_id
            AND parent.name = child.parent_context
            AND parent.file_path = child.file_path
            AND (parent.type IN ['class_definition', 'class_declaration', 'Class'])
            MERGE (parent)-[r:CONTAINS]->(child)
            RETURN count(r) AS rel_count
            """
            result = await self._graph_storage.execute_write_query(
                cypher, {"project_id": project_id}
            )
            rel_count = result[0].get("rel_count", 0) if result else 0
            logger.info(f"Created {rel_count} CONTAINS relationships")
        except Exception as e:
            logger.error(f"Failed to build CONTAINS relationships: {e}")

        # File → top-level symbols (no parent_context): module-level CONTAINS.
        try:
            cypher = """
            MATCH (f:File) WHERE f.project_id = $project_id
            MATCH (s) WHERE s.project_id = $project_id
              AND s.file_path = f.file_path
              AND (s.parent_context IS NULL OR s.parent_context = '')
              AND NOT s:File
              AND coalesce(s.type, '') <> 'module_summary'
            MERGE (f)-[r:CONTAINS]->(s)
            RETURN count(r) AS rel_count
            """
            result = await self._graph_storage.execute_write_query(
                cypher, {"project_id": project_id}
            )
            rel_count = result[0].get("rel_count", 0) if result else 0
            logger.info(f"Created {rel_count} module-level CONTAINS relationships")
        except Exception as e:
            logger.error(f"Failed to build module-level CONTAINS: {e}")

    async def _build_imports(self, project_id: str):
        try:
            cypher = """
            MATCH (a) WHERE a.project_id = $project_id AND a.imports IS NOT NULL
            UNWIND a.imports AS import_path
            WITH a, import_path,
                 CASE
                   WHEN import_path STARTS WITH 'from '
                     THEN replace(split(import_path, ' import ')[0], 'from ', '')
                   ELSE import_path
                 END AS cleaned_import
            WITH a, cleaned_import,
                 split(cleaned_import, '.')[-1] AS import_name
            OPTIONAL MATCH (b) WHERE b.project_id = $project_id AND b.name = import_name
            // Collect every same-named candidate, then pick exactly one to
            // avoid spamming IMPORTS edges across all classes/methods sharing
            // a common name. Prefer module-level (File or top-level Class).
            WITH a, collect(b) AS candidates
            WITH a,
                 coalesce(
                   head([x IN candidates WHERE x:File]),
                   head([x IN candidates WHERE x.parent_context IS NULL OR x.parent_context = '']),
                   head(candidates)
                 ) AS b
            WHERE b IS NOT NULL AND b <> a
            MERGE (a)-[r:IMPORTS]->(b)
            RETURN count(r) AS rel_count
            """
            result = await self._graph_storage.execute_write_query(
                cypher, {"project_id": project_id}
            )
            rel_count = result[0].get("rel_count", 0) if result else 0
            logger.info(f"Created {rel_count} IMPORTS relationships")
        except Exception as e:
            logger.error(f"Failed to build IMPORTS relationships: {e}")

    async def _clean_nodes(self, project_id: str, file_paths: list[str]):
        """Delete all symbols and vectors for the given files.

        Args:
            project_id: Project identifier
            file_paths: List of file paths to clean
        """
        if not file_paths:
            return
        try:
            logger.info(f"Cleaning up {len(file_paths)} deleted files...")
            await self._graph_storage.delete_files(project_id, file_paths)
            collection_name = f"repo_{project_id}"
            await self._vector_storage.delete_files(
                collection_name, project_id, file_paths
            )
        except Exception as e:
            logger.error(f"Failed to clean nodes: {e}")

    async def _finalize_progress(
        self,
        project_id: str,
        project_path: str,
        commit_hash: str | None,
        wiki_follows: bool = False,
    ):
        """Mark indexing as complete and persist final status.

        When wiki_follows is True, transitions to wiki_generating status so the
        frontend EventSource stays connected during wiki doc generation.
        When wiki_follows is False, emits the final 'complete' event immediately.

        Args:
            project_id: Project identifier
            project_path: Local repo path
            commit_hash: Final commit hash
            wiki_follows: If True, defer the complete event until wiki gen finishes
        """
        try:
            if wiki_follows:
                await self._progress_service.transition_to_wiki_phase(
                    project_id, project_path, commit_hash=commit_hash
                )
            else:
                await self._progress_service.finalize(
                    project_id, RepoStatus.indexed, project_path, commit_hash=commit_hash
                )
        except Exception as e:
            logger.error(f"Failed to persist final status: {e}")

    async def _store_metadata_files(self, repo_id: str, project_path: str):
        """Store README, config, Docker, and CI/CD files as MetadataFile nodes in Neo4j.

        This ensures wiki generation can retrieve file contents even when
        local_path is unavailable (standalone API calls after cleanup).

        Args:
            repo_id: Repository identifier
            project_path: Local path to cloned repo
        """
        try:
            await self._graph_storage.execute_write_query(
                "MATCH (m:MetadataFile {project_id: $pid}) DETACH DELETE m",
                {"pid": repo_id},
            )
        except Exception:
            pass

        repo_dir = Path(project_path)
        metadata_files: list[tuple[str, str, dict]] = []

        readme_candidates = ["README.md", "readme.md", "README.MD", "Readme.md"]
        for candidate in readme_candidates:
            readme_path = repo_dir / candidate
            if readme_path.is_file():
                try:
                    content = readme_path.read_text(encoding="utf-8", errors="replace")
                    node_id = f"{repo_id}_meta_README"
                    metadata_files.append(
                        (
                            node_id,
                            "MetadataFile",
                            {
                                "project_id": repo_id,
                                "filename": "README",
                                "content": content[:20000],
                                "category": "readme",
                            },
                        )
                    )
                    break
                except OSError:
                    pass

        config_candidates = [
            "package.json",
            "pyproject.toml",
            "Cargo.toml",
            "go.mod",
            "build.gradle",
            "pom.xml",
            "composer.json",
            "Gemfile",
            "requirements.txt",
            "setup.py",
            "Makefile",
        ]
        for candidate in config_candidates:
            config_path = repo_dir / candidate
            if config_path.is_file():
                try:
                    content = config_path.read_text(encoding="utf-8", errors="replace")
                    node_id = f"{repo_id}_meta_{candidate.replace('.', '_').replace('/', '_')}"
                    metadata_files.append(
                        (
                            node_id,
                            "MetadataFile",
                            {
                                "project_id": repo_id,
                                "filename": candidate,
                                "content": content[:5000],
                                "category": "config",
                            },
                        )
                    )
                except OSError:
                    pass

        docker_candidates = ["Dockerfile", "docker-compose.yml", "docker-compose.yaml"]
        for candidate in docker_candidates:
            docker_path = repo_dir / candidate
            if docker_path.is_file():
                try:
                    content = docker_path.read_text(encoding="utf-8", errors="replace")
                    node_id = f"{repo_id}_meta_{candidate.replace('.', '_').replace('/', '_')}"
                    metadata_files.append(
                        (
                            node_id,
                            "MetadataFile",
                            {
                                "project_id": repo_id,
                                "filename": candidate,
                                "content": content[:5000],
                                "category": "docker",
                            },
                        )
                    )
                except OSError:
                    pass

        workflows_dir = repo_dir / ".github" / "workflows"
        if workflows_dir.is_dir():
            for wf_file in sorted(workflows_dir.glob("*.yml")) + sorted(
                workflows_dir.glob("*.yaml")
            ):
                try:
                    content = wf_file.read_text(encoding="utf-8", errors="replace")
                    node_id = f"{repo_id}_meta_github_{wf_file.name.replace('.', '_')}"
                    metadata_files.append(
                        (
                            node_id,
                            "MetadataFile",
                            {
                                "project_id": repo_id,
                                "filename": f".github/workflows/{wf_file.name}",
                                "content": content[:5000],
                                "category": "cicd",
                            },
                        )
                    )
                except OSError:
                    pass

        if metadata_files:
            try:
                await self._graph_storage.add_nodes_batch(metadata_files)
                logger.info(
                    f"Stored {len(metadata_files)} metadata files in Neo4j for repo {repo_id}"
                )
            except Exception as e:
                logger.warning(f"Failed to store metadata files in Neo4j: {e}")

    async def _should_trigger_wiki(self, repo_id: str) -> bool:
        """Check whether wiki generation should follow indexing for this repo.

        Returns True when the Neo4j content has changed (ContentHashService says
        we should NOT skip), False when content is unchanged or an error occurs.

        Args:
            repo_id: Repository identifier

        Returns:
            True if wiki generation should be triggered
        """
        try:
            from src.adapters.enles_wiki.services.content_hash_service import (
                ContentHashService,
            )
            from src.dependencies import get_redis_service

            hash_svc = ContentHashService(
                neo4j_storage=self._graph_storage,
                redis_service=get_redis_service(),
            )
            return not await hash_svc.should_skip(repo_id)
        except Exception as e:
            logger.warning(
                f"Failed to check wiki trigger condition for repo {repo_id}: {e}. Defaulting to trigger."
            )
            return True

    async def _trigger_wiki_docs(
        self, repo_id: str, repo_name: str = "", local_path: str = ""
    ):
        """Trigger wiki doc generation via Celery task.

        Checks ContentHashService first — if Neo4j data unchanged,
        skips queuing entirely to save worker resources.

        Args:
            repo_id: Repository identifier
            repo_name: Repository display name
            local_path: Local file system path to the cloned repo
        """
        from src.adapters.enles_wiki.services.content_hash_service import (
            ContentHashService,
        )
        from src.dependencies import get_redis_service

        hash_svc = ContentHashService(
            neo4j_storage=self._graph_storage,
            redis_service=get_redis_service(),
        )
        if await hash_svc.should_skip(repo_id):
            logger.info(
                "Content unchanged for repo %s, skipping wiki doc generation", repo_id
            )
            # Indexing is done but wiki was skipped — still need to finalise
            # so the SSE 'complete' event is emitted and the frontend closes.
            await self._progress_service.finalize_wiki_phase(repo_id)
            return

        from src.adapters.services.workers.celery.task_queues.wiki_doc_task_queue import (
            plan_wiki_docs_task,
        )

        plan_wiki_docs_task.s(repo_id).apply_async()
        logger.info(f"Triggered wiki doc generation for repo {repo_id}")

    def _get_generator(self):
        """Get the LLM generator from indexers.

        Returns:
            EnlesGenerator instance or None
        """
        for indexer in self._indexers:
            if hasattr(indexer, "_unified_generator") and indexer._unified_generator:
                return indexer._unified_generator
        return None

    async def cleanup(self) -> Result[None, Error]:
        """Clean up resources.

        Returns:
            Ok result
        """
        return Return.ok(None)
