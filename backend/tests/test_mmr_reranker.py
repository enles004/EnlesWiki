import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.models import SearchResult
from src.adapters.enles_wiki.retrieval.mmr_reranker import MMRReranker


def _make_result(
    node_id: str, score: float, file_path: str = "src/main.py"
) -> SearchResult:
    return SearchResult(
        code_text=f"code_{node_id}",
        file_path=file_path,
        start_line=1,
        end_line=10,
        node_id=node_id,
        score=score,
        metadata={},
    )


class TestMMRInit:
    def test_default_lambda(self):
        mmr = MMRReranker()
        assert mmr._lambda == 0.7

    def test_custom_lambda(self):
        mmr = MMRReranker(lambda_param=0.5)
        assert mmr._lambda == 0.5


class TestMMRNoVectors:
    def setup_method(self):
        self.mmr = MMRReranker(lambda_param=0.7)

    def test_empty_results_returns_ok(self):
        result = self.mmr.rerank([])
        assert result.is_ok()
        assert result.ok_value == []

    def test_no_vectors_returns_err(self):
        results = [_make_result("a", 0.9), _make_result("b", 0.5)]
        result = self.mmr.rerank(results)
        assert result.is_err()
        assert result.err_value.code == "mmr_no_vectors"

    def test_query_vector_only_no_result_vectors_returns_err(self):
        results = [_make_result("a", 0.9)]
        result = self.mmr.rerank(results, query_vector=[1.0, 0.0])
        assert result.is_err()
        assert result.err_value.code == "mmr_no_vectors"

    def test_result_vectors_only_no_query_vector_returns_err(self):
        results = [_make_result("a", 0.9)]
        result = self.mmr.rerank(results, result_vectors={"a": [1.0, 0.0]})
        assert result.is_err()
        assert result.err_value.code == "mmr_no_vectors"


class TestMMRWithVectors:
    def setup_method(self):
        self.mmr = MMRReranker(lambda_param=0.7)

    def test_vector_mmr_basic(self):
        query_vec = [1.0, 0.0, 0.0]
        results = [
            _make_result("a", 0.9),
            _make_result("b", 0.7),
            _make_result("c", 0.5),
        ]
        result_vectors = {
            "a": [0.9, 0.1, 0.0],
            "b": [0.3, 0.9, 0.0],
            "c": [0.1, 0.1, 0.9],
        }

        result = self.mmr.rerank(
            results, query_vector=query_vec, result_vectors=result_vectors, top_k=3
        )

        assert result.is_ok()
        out = result.ok_value
        assert len(out) == 3
        assert out[0].node_id == "a"
        assert all(r.metadata.get("reranked_by") == "mmr" for r in out)

    def test_vector_mmr_diversifies_similar(self):
        query_vec = [1.0, 0.0]
        results = [
            _make_result("a", 0.9),
            _make_result("b", 0.85),
            _make_result("c", 0.5),
        ]
        result_vectors = {
            "a": [0.9, 0.1],
            "b": [0.88, 0.12],
            "c": [0.1, 0.9],
        }

        result = self.mmr.rerank(
            results, query_vector=query_vec, result_vectors=result_vectors, top_k=3
        )

        assert result.is_ok()
        ids = [r.node_id for r in result.ok_value]
        assert "c" in ids

    def test_top_k_limits(self):
        query_vec = [1.0, 0.0]
        results = [_make_result(str(i), 0.9 - i * 0.1) for i in range(10)]
        result_vectors = {str(i): [0.9 - i * 0.1, i * 0.1] for i in range(10)}

        result = self.mmr.rerank(
            results, query_vector=query_vec, result_vectors=result_vectors, top_k=3
        )

        assert result.is_ok()
        assert len(result.ok_value) == 3

    def test_no_matching_embeddings_returns_err(self):
        query_vec = [1.0, 0.0]
        results = [_make_result("a", 0.9), _make_result("b", 0.5)]
        result_vectors = {"x": [1.0, 0.0]}

        result = self.mmr.rerank(
            results, query_vector=query_vec, result_vectors=result_vectors, top_k=3
        )

        assert result.is_err()
        assert result.err_value.code == "mmr_no_embeddings"
