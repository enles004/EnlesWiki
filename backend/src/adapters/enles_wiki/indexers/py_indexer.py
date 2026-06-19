import logging
import asyncio
import os

from libs.result import Result, Return, Error, Err
from src.adapters.services.tree_sitter_client import TreeSitterClient
from src.adapters.enles_wiki.llm.enles_generator import EnlesGenerator
from src.adapters.enles_wiki.indexers.metadata_builder import build_semantic_metadata
from src.adapters.enles_wiki.indexers.metadata_rules import MetadataRules
from src.app.enles_wiki.indexer import Indexer
from src.domain.models import IndexResult
from src.domain.semantic_metadata import ChunkFacts

logger = logging.getLogger(__name__)


MIN_CODE_LENGTH = 5


class PyIndexer(Indexer):
    EXTENSIONS: frozenset[str] = frozenset({".py", ".pyi"})

    def __init__(
        self,
        ts_client: TreeSitterClient,
        unified_generator: EnlesGenerator = None,
        framework: str = "",
        confidence_threshold: float = 0.6,
        always_llm_for: list[str] = None,
    ):
        self._ts_client = ts_client
        self._unified_generator = unified_generator
        self._framework = framework
        self._metadata_rules = MetadataRules(confidence_threshold=confidence_threshold)
        self._always_llm_for = always_llm_for or [
            "export",
            "public",
            "api",
            "create",
            "update",
            "delete",
        ]

    async def index(
        self, file_path: str, project_id: str, project_root: str = None
    ) -> Result[IndexResult, Error]:
        """Backward compatibility: perform full indexing with LLM calls for a single file."""
        try:
            extract_res = await self.extract_symbols(
                file_path, project_id, project_root
            )
            if extract_res.is_err():
                return Err(extract_res.err_value)

            symbols = extract_res.unwrap()
            indexed_symbols = []

            symbols_needing_llm = [s for s in symbols if s.get("_needs_llm")]
            symbols_trivial = [s for s in symbols if not s.get("_needs_llm")]

            # Process trivial symbols
            for s in symbols_trivial:
                indexed_symbols.append(
                    self.build_symbol_entry(
                        s,
                        s.get("docstring", ""),
                        build_semantic_metadata(
                            s, rule_metadata=s.get("_rule_metadata")
                        ),
                        project_id,
                        file_path,
                        project_root,
                    )
                )

            llm_call_count = 0
            batch_size = (
                self._unified_generator.setting.batch_size
                if self._unified_generator
                else 10
            )

            for i in range(0, len(symbols_needing_llm), batch_size):
                batch = symbols_needing_llm[i : i + batch_size]
                batch_facts = []
                batch_code = []
                batch_docs = []

                for s in batch:
                    facts = self.create_facts(s, file_path, project_root)
                    batch_facts.append(facts)
                    batch_code.append(s.get("content", ""))
                    batch_docs.append(s.get("docstring", ""))

                results = await self._unified_generator.generate_batch(
                    batch_facts, batch_code, batch_docs
                )
                if results.is_ok():
                    generated_items = results.unwrap()
                    for s_item, (gen_doc, meta) in zip(batch, generated_items):
                        final_doc = (
                            gen_doc
                            if (gen_doc and not s_item.get("docstring"))
                            else s_item.get("docstring", "")
                        )
                        indexed_symbols.append(
                            self.build_symbol_entry(
                                s_item,
                                final_doc,
                                meta,
                                project_id,
                                file_path,
                                project_root,
                            )
                        )
                    llm_call_count += 1
                else:
                    for s_item in batch:
                        indexed_symbols.append(
                            self.build_symbol_entry(
                                s_item,
                                s_item.get("docstring", ""),
                                build_semantic_metadata(
                                    s_item,
                                    rule_metadata=s_item.get("_rule_metadata"),
                                ),
                                project_id,
                                file_path,
                                project_root,
                            )
                        )

            return Return.ok(
                IndexResult(
                    symbols=indexed_symbols, usage_stats={"llm_calls": llm_call_count}
                )
            )

        except Exception as e:
            logger.error(f"Index failed for {file_path}: {e}")
            return Err(Error(message=str(e), code="parsing_failed"))

    async def extract_symbols(
        self, file_path: str, project_id: str, project_root: str = None
    ) -> Result[list[dict], Error]:
        try:
            symbols = await self._ts_client.get_document_symbols(file_path)

            for s in symbols:
                content = s.get("content", "")

                needs_llm = self._unified_generator is not None
                s["_needs_llm"] = needs_llm

                extracted = self._metadata_rules.extract(s)
                s["_rule_metadata"] = {
                    "file_type": extracted.file_type,
                    "domain": extracted.domain,
                    "responsibilities": extracted.responsibilities,
                    "side_effects": extracted.side_effects,
                    "confidence": extracted.confidence,
                }

            return Return.ok(symbols)
        except Exception as e:
            logger.error(f"Extract symbols failed for {file_path}: {e}")
            return Err(Error(message=str(e), code="extraction_failed"))

    def create_facts(
        self, s: dict, file_path: str, project_root: str = None
    ) -> ChunkFacts:
        rel_file_path = file_path
        if project_root:
            rel_file_path = os.path.relpath(file_path, project_root)

        return ChunkFacts(
            file_path=rel_file_path,
            language="python",
            framework=self._framework,
            chunk_type=s.get("chunk_type", "function"),
            name=s["name"],
            imports=s.get("imports", []),
            decorators=s.get("decorators", []),
            parameters=s.get("parameters", ""),
            return_type=s.get("return_type", ""),
            calls=s.get("calls", []),
            parent_context=s.get("parent_context"),
        )

    def build_symbol_entry(
        self, s, docstring, metadata, project_id, file_path, project_root=None
    ):
        rel_file_path = file_path
        if project_root:
            rel_file_path = os.path.relpath(file_path, project_root)

        content = s.get("content", "")
        chunk_suffix = f"_chunk_{s.get('chunk_index', 0)}" if s.get("is_chunk") else ""
        symbol_id = (
            f"{project_id}_{rel_file_path}_{s['name']}_{s['start_line']}{chunk_suffix}"
        )

        description = self._create_description(
            name=s["name"],
            kind=s["type"],
            code=content,
            docstring=docstring,
            file_path=rel_file_path,
            semantic_metadata=metadata.to_dict(),
        )

        return {
            "id": symbol_id,
            "name": s["name"],
            "type": s["type"],
            "chunk_type": s.get("chunk_type", "function"),
            "start_line": s["start_line"],
            "end_line": s["end_line"],
            "content": content,
            "file_path": rel_file_path,
            "project_id": project_id,
            "calls": s.get("calls", []),
            "is_chunk": s.get("is_chunk", False),
            "chunk_index": s.get("chunk_index", 0),
            "docstring": docstring,
            "decorators": s.get("decorators", []),
            "parameters": s.get("parameters", ""),
            "return_type": s.get("return_type", ""),
            "imports": s.get("imports", []),
            "parent_context": s.get("parent_context"),
            "base_classes": s.get("base_classes", []),
            "description": description,
            "semantic_metadata": metadata.to_dict(),
        }

    async def support_language(self, language: str) -> Result[bool, Error]:
        return Return.ok(language.lower() == "python")

    def _create_description(
        self,
        name: str,
        kind: str,
        code: str,
        docstring: str,
        file_path: str,
        semantic_metadata: dict = None,
    ) -> str:
        kind_display = kind.replace("_definition", "").capitalize()
        parts = [f"{kind_display} `{name}` in `{file_path}`"]

        if semantic_metadata and semantic_metadata.get("summary"):
            parts.append(f": {semantic_metadata['summary']}")
        elif docstring:
            first_line = docstring.split("\n")[0].strip()
            parts.append(f": {first_line}")
        else:
            lines = code.split("\n")
            if len(lines) > 1:
                parts.append(f" ({len(lines)} lines)")

        return "".join(parts)
