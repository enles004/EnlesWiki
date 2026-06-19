import logging

from langchain_classic.retrievers import EnsembleRetriever
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from src.domain.models import SearchResult

logger = logging.getLogger(__name__)


class _StaticRetriever(BaseRetriever):
    """Wraps a pre-computed result list as a LangChain BaseRetriever.

    Used to feed our SearchResult/BM25 data into EnsembleRetriever's
    RRF algorithm without needing a live vector store.

    Attributes:
        documents: Pre-ranked documents to return
    """

    documents: list[Document] = []

    class Config:
        arbitrary_types_allowed = True

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        return self.documents

    async def _aget_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        return self.documents


class RRFFusion:
    """Reciprocal Rank Fusion using langchain_classic EnsembleRetriever.

    Delegates the actual RRF computation to EnsembleRetriever which
    implements: score(d) = sum(1 / (c + rank_i(d))).

    Args:
        k: RRF damping constant (maps to EnsembleRetriever's `c` param).
            Higher values smooth out rank differences.
    """

    def __init__(self, k: int = 60):
        self._k = k

    def fuse(
        self,
        semantic_results: list[SearchResult],
        bm25_results: list[tuple[str, float]],
    ) -> list[SearchResult]:
        """Merge semantic and BM25 result lists using RRF via EnsembleRetriever.

        Args:
            semantic_results: Results from vector/graph retrieval, sorted by score
            bm25_results: Results from BM25 as (doc_id, score) tuples

        Returns:
            Fused results sorted by RRF score, descending
        """
        if not semantic_results and not bm25_results:
            return []

        if not bm25_results:
            return semantic_results

        if not semantic_results:
            return self._bm25_only_results(bm25_results)

        semantic_docs = [
            Document(
                page_content=r.code_text,
                metadata={
                    "node_id": r.node_id,
                    "file_path": r.file_path,
                    "start_line": r.start_line,
                    "end_line": r.end_line,
                    "score": r.score,
                    **r.metadata,
                },
            )
            for r in semantic_results
        ]

        bm25_docs = [
            Document(
                page_content="",
                metadata={
                    "node_id": doc_id,
                    "file_path": "",
                    "start_line": 0,
                    "end_line": 0,
                    "score": score,
                    "source": "bm25",
                },
            )
            for doc_id, score in bm25_results
        ]

        semantic_retriever = _StaticRetriever(documents=semantic_docs)
        bm25_retriever = _StaticRetriever(documents=bm25_docs)

        ensemble = EnsembleRetriever(
            retrievers=[semantic_retriever, bm25_retriever],
            weights=[0.5, 0.5],
            c=self._k,
        )

        fused_docs = ensemble.invoke("")

        semantic_map = {r.node_id: r for r in semantic_results}
        bm25_map = {doc_id: score for doc_id, score in bm25_results}

        fused = []
        for doc in fused_docs:
            node_id = doc.metadata.get("node_id", "")
            original = semantic_map.get(node_id)

            if original:
                fused.append(
                    SearchResult(
                        code_text=original.code_text,
                        file_path=original.file_path,
                        start_line=original.start_line,
                        end_line=original.end_line,
                        node_id=node_id,
                        score=doc.metadata.get("score", 0.0),
                        metadata={
                            **original.metadata,
                            "fusion_method": "rrf",
                        },
                    )
                )
            else:
                fused.append(
                    SearchResult(
                        code_text="",
                        file_path="",
                        start_line=0,
                        end_line=0,
                        node_id=node_id,
                        score=bm25_map.get(node_id, 0.0),
                        metadata={"fusion_method": "rrf", "source": "bm25_only"},
                    )
                )

        logger.info(
            f"RRF fusion (langchain EnsembleRetriever): "
            f"{len(semantic_results)} semantic + {len(bm25_results)} BM25 "
            f"-> {len(fused)} fused results"
        )

        return fused

    def _bm25_only_results(
        self, bm25_results: list[tuple[str, float]]
    ) -> list[SearchResult]:
        """Convert BM25 results to SearchResult when no semantic results exist.

        Args:
            bm25_results: BM25 results as (doc_id, score) tuples

        Returns:
            List of SearchResult objects
        """
        return [
            SearchResult(
                code_text="",
                file_path="",
                start_line=0,
                end_line=0,
                node_id=doc_id,
                score=score,
                metadata={"fusion_method": "bm25_only"},
            )
            for doc_id, score in bm25_results
        ]

    def fuse_multi(
        self, result_lists: list[list[tuple[str, float]]]
    ) -> list[tuple[str, float]]:
        """Fuse multiple ranked lists using EnsembleRetriever.

        Args:
            result_lists: List of ranked lists, each containing (doc_id, score)

        Returns:
            Fused list of (doc_id, rrf_score) sorted descending
        """
        if not result_lists:
            return []

        retrievers = []
        for ranked_list in result_lists:
            docs = [
                Document(
                    page_content=doc_id,
                    metadata={"node_id": doc_id, "score": score},
                )
                for doc_id, score in ranked_list
            ]
            retrievers.append(_StaticRetriever(documents=docs))

        weights = [1.0 / len(retrievers)] * len(retrievers)

        ensemble = EnsembleRetriever(
            retrievers=retrievers,
            weights=weights,
            c=self._k,
        )

        fused_docs = ensemble.invoke("")

        return [
            (doc.metadata.get("node_id", ""), doc.metadata.get("score", 0.0))
            for doc in fused_docs
        ]
