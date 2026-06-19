import asyncio
import logging
from pathlib import Path

from src.domain.retrieval_plan import PlanQueries, QueryMode, RetrievalPlan
from src.app.use_cases.repos.get_repo_internal import (
    GetRepoInternalUseCase,
    GetRepoInternalCommand,
)

logger = logging.getLogger(__name__)


class ZedTools:
    """Retrieval tools used by the Zed agent for code search operations."""

    def __init__(
        self,
        retriever,
        iterative_retriever=None,
        get_repo_uc: GetRepoInternalUseCase = None,
    ):
        self._retriever = retriever
        self._iterative_retriever = iterative_retriever
        self._get_repo_uc = get_repo_uc

    async def hybrid_search(
        self, queries: list[str], top_k: int, project_id: str
    ) -> list[dict]:
        """Run parallel hybrid retrieval across multiple queries.

        Args:
            queries: List of search query strings.
            top_k: Maximum number of results per query.
            project_id: Target project identifier.

        Returns:
            List of snippet dicts with node_id, file_path, start_line,
            end_line, code_text, and score keys.
        """
        tasks = [
            self._retriever.retrieve(query, top_k, project_id) for query in queries
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        snippets: list[dict] = []
        for result in results:
            if isinstance(result, Exception):
                logger.error("Parallel retrieval error: %s", result)
                continue
            if result.is_ok():
                for item in result.unwrap():
                    snippets.append(
                        {
                            "node_id": item.node_id,
                            "file_path": item.file_path,
                            "start_line": item.start_line,
                            "end_line": item.end_line,
                            "code_text": item.code_text,
                            "score": item.score,
                        }
                    )
        return snippets

    async def iterative_search(
        self, queries: list[str], top_k: int, project_id: str
    ) -> list[dict]:
        """Run deep multi-round iterative retrieval for complex queries.

        Falls back to hybrid_search on failure.

        Args:
            queries: List of search query strings.
            top_k: Maximum number of results per query.
            project_id: Target project identifier.

        Returns:
            List of snippet dicts from iterative retrieval.
        """
        plan = RetrievalPlan(
            mode=QueryMode.THINKING,
            query_type="agent_retrieval",
            queries=PlanQueries(
                keyword=queries[:1],
                semantic=queries,
            ),
        )
        try:
            return await self._iterative_retriever.retrieve(plan, project_id)
        except Exception as exc:
            logger.error("Iterative retrieval failed: %s", exc)
            return await self.hybrid_search(queries, top_k, project_id)

    async def symbol_lookup(
        self, symbol_name: str, project_id: str, top_k: int = 5
    ) -> list[dict]:
        """Look up a specific symbol by name using hybrid search.

        Args:
            symbol_name: Name of the function or class to find.
            project_id: Target project identifier.
            top_k: Maximum number of results to return.

        Returns:
            List of snippet dicts matching the symbol.
        """
        return await self.hybrid_search([symbol_name], top_k, project_id)

    @property
    def has_iterative_support(self) -> bool:
        """Return True if iterative retriever is available."""
        return self._iterative_retriever is not None

    @staticmethod
    def deduplicate(snippets: list[dict]) -> list[dict]:
        """Deduplicate snippets by node_id, keeping highest scored.

        Args:
            snippets: List of snippet dicts with node_id and score keys.

        Returns:
            Deduplicated list of snippet dicts.
        """
        best: dict[str, dict] = {}
        for snippet in snippets:
            node_id = snippet.get("node_id")
            if node_id is None:
                continue
            existing = best.get(node_id)
            if existing is None or snippet.get("score", 0.0) > existing.get(
                "score", 0.0
            ):
                best[node_id] = snippet
        return list(best.values())

    async def read_project_file(self, file_path: str, project_id: str) -> list[dict]:
        """Read dependency/manifest files from the cloned repository.

        When file_path is "auto", the repo fingerprint is consulted to discover
        which manifest files were detected at ingestion time (e.g. pyproject.toml,
        package.json). All found files are returned so the LLM has the full picture
        without guessing file names.

        Args:
            file_path: Relative path to read, or "auto" to resolve from fingerprint.
            project_id: Target project identifier (corresponds to repo_id).

        Returns:
            List of snippet dicts, one per file read.
        """
        if not self._get_repo_uc:
            logger.error("GetRepoInternalUseCase not configured in ZedTools.")
            return [
                {
                    "node_id": f"file_read_error_{file_path}",
                    "file_path": file_path,
                    "start_line": 1,
                    "end_line": 1,
                    "code_text": f"Error: Database access not configured in ZedTools. Can't read local path for {file_path}",
                    "score": 0.0,
                }
            ]

        try:
            repo_res = await self._get_repo_uc.execute(
                GetRepoInternalCommand(repo_id=project_id)
            )
            if repo_res.is_err():
                logger.error(
                    "Repository not found in DB for project_id: %s", project_id
                )
                return [
                    {
                        "node_id": f"file_read_error_{file_path}",
                        "file_path": file_path,
                        "start_line": 1,
                        "end_line": 1,
                        "code_text": f"Error: Repository not found in DB for project_id: {project_id}",
                        "score": 0.0,
                    }
                ]

            repo = repo_res.ok_value.repo
            if not repo.local_path:
                logger.error("Local path not set in DB for repository: %s", project_id)
                return [
                    {
                        "node_id": f"file_read_error_{file_path}",
                        "file_path": file_path,
                        "start_line": 1,
                        "end_line": 1,
                        "code_text": f"Error: Local clone path not found/configured for repository: {project_id}",
                        "score": 0.0,
                    }
                ]

            local_path = repo.local_path

            # "auto" mode: resolve target files from the fingerprint recorded
            # at ingestion time instead of guessing hard-coded names.
            if file_path == "auto":
                dep_files: list[str] = (repo.fingerprint or {}).get(
                    "dependency_files", []
                )
                if not dep_files:
                    return [
                        {
                            "node_id": "file_read_auto_none",
                            "file_path": "auto",
                            "start_line": 1,
                            "end_line": 1,
                            "code_text": "No dependency/manifest files were detected during ingestion for this repository.",
                            "score": 0.0,
                        }
                    ]
                # Read all detected dependency files and return them together.
                results: list[dict] = []
                for dep_file in dep_files:
                    results.extend(
                        await self._read_single_file(Path(local_path), dep_file)
                    )
                return results

        except Exception as e:
            logger.exception("Failed to fetch repository from database: %s", e)
            return [
                {
                    "node_id": f"file_read_error_{file_path}",
                    "file_path": file_path,
                    "start_line": 1,
                    "end_line": 1,
                    "code_text": f"Error accessing database: {str(e)}",
                    "score": 0.0,
                }
            ]

        return await self._read_single_file(Path(local_path), file_path)

    async def _read_single_file(self, local_root: Path, file_path: str) -> list[dict]:
        """Read one file and return a snippet dict."""
        full_path = local_root / file_path
        if not full_path.is_file():
            logger.warning("File not found at path: %s", full_path)
            return [
                {
                    "node_id": f"file_read_error_{file_path}",
                    "file_path": file_path,
                    "start_line": 1,
                    "end_line": 1,
                    "code_text": f"Error: File not found at relative path '{file_path}' in the cloned repository.",
                    "score": 0.0,
                }
            ]

        try:
            content = full_path.read_text(encoding="utf-8", errors="replace")
            # Limit the content size to prevent token overflow (e.g. max 15000 chars)
            truncated_content = content[:15000]
            if len(content) > 15000:
                truncated_content += (
                    "\n\n... [Content truncated due to size limits] ..."
                )

            return [
                {
                    "node_id": f"file_read_{file_path}",
                    "file_path": file_path,
                    "start_line": 1,
                    "end_line": len(truncated_content.splitlines()),
                    "code_text": truncated_content,
                    "score": 1.0,
                }
            ]
        except Exception as e:
            logger.exception("Error reading file %s: %s", full_path, e)
            return [
                {
                    "node_id": f"file_read_error_{file_path}",
                    "file_path": file_path,
                    "start_line": 1,
                    "end_line": 1,
                    "code_text": f"Error reading file '{file_path}': {str(e)}",
                    "score": 0.0,
                }
            ]
