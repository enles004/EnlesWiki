import logging
from typing import Optional

from langchain_core.vectorstores import VectorStore
from libs.result import Result, Return, Error, Err

from src.domain.models import SearchResult

logger = logging.getLogger(__name__)


class MMRReranker:
    """Maximal Marginal Relevance using langchain_core VectorStore.

    Requires either a VectorStore or pre-computed embedding vectors.
    Returns Err if neither is available.

    Args:
        lambda_param: Trade-off between relevance (1.0) and diversity (0.0).
    """

    def __init__(self, lambda_param: float = 0.7):
        self._lambda = lambda_param

    def rerank(
        self,
        results: list[SearchResult],
        query_vector: Optional[list[float]] = None,
        result_vectors: Optional[dict[str, list[float]]] = None,
        top_k: int = 10,
        vector_storage: Optional[VectorStore] = None,
    ) -> Result[list[SearchResult], Error]:
        """Rerank results using MMR via LangChain.

        Args:
            results: Candidate results to rerank
            query_vector: Query embedding vector
            result_vectors: Pre-computed result embedding vectors by node_id
            top_k: Number of results to return after diversification
            vector_storage: Optional LangChain VectorStore for native MMR

        Returns:
            Result with diversified results, or Err if no vectors available
        """
        if not results:
            return Return.ok([])

        top_k = min(top_k, len(results))

        if vector_storage and query_vector:
            return self._rerank_with_vectorstore(
                results, query_vector, vector_storage, top_k
            )

        if query_vector and result_vectors:
            return self._rerank_with_vectors(
                results, query_vector, result_vectors, top_k
            )

        return Err(
            Error(
                code="mmr_no_vectors",
                message="MMR requires query_vector and either result_vectors or vector_storage",
            )
        )

    def _rerank_with_vectorstore(
        self,
        results: list[SearchResult],
        query_vector: list[float],
        vector_storage: VectorStore,
        top_k: int,
    ) -> Result[list[SearchResult], Error]:
        """MMR using LangChain VectorStore's native implementation.

        Args:
            results: Candidate results
            query_vector: Query embedding
            vector_storage: LangChain VectorStore with MMR support
            top_k: Number of diverse results

        Returns:
            Result with diversified results, or Err on failure
        """
        try:
            docs = vector_storage.max_marginal_relevance_search_by_vector(
                embedding=query_vector,
                k=top_k,
                fetch_k=len(results),
                lambda_mult=self._lambda,
            )

            result_map = {r.node_id: r for r in results}

            mmr_results = []
            for doc in docs:
                node_id = doc.metadata.get("original_id", "")
                original = result_map.get(node_id)
                if original:
                    mmr_results.append(
                        SearchResult(
                            code_text=original.code_text,
                            file_path=original.file_path,
                            start_line=original.start_line,
                            end_line=original.end_line,
                            node_id=original.node_id,
                            score=round(original.score, 6),
                            metadata={**original.metadata, "reranked_by": "mmr"},
                        )
                    )

            logger.info(
                f"MMR (VectorStore native): {len(results)} -> {len(mmr_results)} diverse"
            )
            return Return.ok(mmr_results)

        except Exception as e:
            return Err(
                Error(
                    code="mmr_vectorstore_failed",
                    message=f"VectorStore MMR failed: {e}",
                )
            )

    def _rerank_with_vectors(
        self,
        results: list[SearchResult],
        query_vector: list[float],
        result_vectors: dict[str, list[float]],
        top_k: int,
    ) -> Result[list[SearchResult], Error]:
        """MMR using langchain_core's standalone MMR utility.

        Args:
            results: Candidate results
            query_vector: Query embedding
            result_vectors: Doc embeddings by node_id
            top_k: Number of diverse results

        Returns:
            Result with diversified results, or Err on failure
        """
        try:
            from langchain_core.vectorstores.utils import (
                maximal_marginal_relevance,
            )
            import numpy as np

            embedding_list = []
            valid_results = []
            for r in results:
                vec = result_vectors.get(r.node_id)
                if vec is not None:
                    embedding_list.append(vec)
                    valid_results.append(r)

            if not embedding_list:
                return Err(
                    Error(
                        code="mmr_no_embeddings",
                        message="None of the results have embedding vectors for MMR",
                    )
                )

            query_np = np.array(query_vector)

            mmr_indices = maximal_marginal_relevance(
                query_np,
                embedding_list,
                lambda_mult=self._lambda,
                k=top_k,
            )

            selected = [valid_results[i] for i in mmr_indices if i < len(valid_results)]

            return Return.ok(
                [
                    SearchResult(
                        code_text=r.code_text,
                        file_path=r.file_path,
                        start_line=r.start_line,
                        end_line=r.end_line,
                        node_id=r.node_id,
                        score=round(r.score, 6),
                        metadata={**r.metadata, "reranked_by": "mmr"},
                    )
                    for r in selected
                ]
            )

        except ImportError as e:
            return Err(
                Error(
                    code="mmr_import_failed",
                    message=f"langchain_core.vectorstores.utils not available: {e}",
                )
            )
        except Exception as e:
            return Err(
                Error(
                    code="mmr_failed",
                    message=f"MMR computation failed: {e}",
                )
            )
