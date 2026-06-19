from config import LLMConfig
from src.adapters.enles_wiki.indexers.py_indexer import PyIndexer
from src.adapters.enles_wiki.indexers.js_ts_indexer import JsTsIndexer
from src.adapters.enles_wiki.llm.enles_generator import EnlesGenerator
from src.adapters.services.tree_sitter_client import TreeSitterClient
from src.domain.project_fingerprint import ProjectFingerprint

from src.adapters.enles_wiki.indexers.java_indexer import JavaIndexer
from src.adapters.enles_wiki.indexers.go_indexer import GoIndexer
from src.adapters.enles_wiki.indexers.csharp_indexer import CSharpIndexer
from src.adapters.enles_wiki.indexers.rust_indexer import RustIndexer

# Registry of all indexer classes — the single source of truth for which
# file extensions the system can actually parse. Adding a new language means
# writing an Indexer subclass and registering it here; no other constant needs
# to be touched.
_INDEXER_CLASSES = [PyIndexer, JsTsIndexer, JavaIndexer, GoIndexer, CSharpIndexer, RustIndexer]


class IndexerFactory:
    @staticmethod
    def get_all_extensions() -> frozenset[str]:
        """Return every file extension that at least one indexer can handle."""
        result: set[str] = set()
        for cls in _INDEXER_CLASSES:
            result.update(cls.EXTENSIONS)
        return frozenset(result)

    @staticmethod
    def create_all_indexers(
        llm_config: LLMConfig = None,
        framework: str = "",
        fingerprint: ProjectFingerprint = None,
    ):
        ts_client = TreeSitterClient()

        unified_generator = None
        if llm_config and llm_config.enable_doc_generation:
            unified_generator = EnlesGenerator(llm_config)

        if not framework and fingerprint and fingerprint.frameworks:
            framework = fingerprint.frameworks[0]

        return [
            PyIndexer(
                ts_client=ts_client,
                unified_generator=unified_generator,
                framework=framework,
            ),
            JsTsIndexer(
                ts_client=ts_client,
                unified_generator=unified_generator,
                framework=framework,
            ),
            JavaIndexer(
                ts_client=ts_client,
                unified_generator=unified_generator,
                framework=framework,
            ),
            GoIndexer(
                ts_client=ts_client,
                unified_generator=unified_generator,
                framework=framework,
            ),
            CSharpIndexer(
                ts_client=ts_client,
                unified_generator=unified_generator,
                framework=framework,
            ),
            RustIndexer(
                ts_client=ts_client,
                unified_generator=unified_generator,
                framework=framework,
            ),
        ]
