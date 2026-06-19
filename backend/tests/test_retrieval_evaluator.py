import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.models import SearchResult
from src.adapters.enles_wiki.retrieval.retrieval_evaluator import (
    RetrievalEvaluator,
    RetrievalEvaluation,
    RagasEvaluation,
)


def _make_result(
    node_id: str, score: float, file_path: str = "src/main.py", code_text: str = ""
) -> SearchResult:
    return SearchResult(
        code_text=code_text or f"def {node_id}(): pass",
        file_path=file_path,
        start_line=1,
        end_line=10,
        node_id=node_id,
        score=score,
        metadata={"name": node_id},
    )


class TestRetrievalEvaluation:
    def test_to_dict(self):
        ev = RetrievalEvaluation(precision=0.8, ndcg=0.9, num_results=5)
        d = ev.to_dict()
        assert d["precision"] == 0.8
        assert d["ndcg"] == 0.9
        assert d["num_results"] == 5

    def test_defaults(self):
        ev = RetrievalEvaluation()
        assert ev.precision == 0.0
        assert ev.num_results == 0


class TestRagasEvaluation:
    def test_to_dict(self):
        ev = RagasEvaluation(faithfulness=0.8)
        d = ev.to_dict()
        assert d["faithfulness"] == 0.8


class TestEvaluatorInit:
    def test_default_threshold(self):
        ev = RetrievalEvaluator()
        assert ev._threshold == 0.5

    def test_custom_threshold(self):
        ev = RetrievalEvaluator(relevance_threshold=0.7)
        assert ev._threshold == 0.7


class TestEvaluateRetrieval:
    def setup_method(self):
        self.evaluator = RetrievalEvaluator(relevance_threshold=0.5)

    def test_empty_results(self):
        ev = self.evaluator.evaluate_retrieval([])
        assert ev.num_results == 0
        assert ev.precision == 0.0

    def test_precision_all_relevant(self):
        results = [_make_result("a", 0.9), _make_result("b", 0.8)]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.precision == 1.0

    def test_precision_half_relevant(self):
        results = [_make_result("a", 0.9), _make_result("b", 0.3)]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.precision == 0.5

    def test_precision_none_relevant(self):
        results = [_make_result("a", 0.2), _make_result("b", 0.1)]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.precision == 0.0

    def test_ndcg_perfect_order(self):
        results = [
            _make_result("a", 0.9),
            _make_result("b", 0.8),
            _make_result("c", 0.7),
        ]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.ndcg == 1.0

    def test_ndcg_worst_order(self):
        results = [
            _make_result("a", 0.1),
            _make_result("b", 0.5),
            _make_result("c", 0.9),
        ]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.ndcg < 1.0

    def test_mrr_first_relevant(self):
        results = [_make_result("a", 0.9)]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.mrr == 1.0

    def test_mrr_second_relevant(self):
        results = [_make_result("a", 0.3), _make_result("b", 0.9)]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.mrr == 0.5

    def test_mrr_none_relevant(self):
        results = [_make_result("a", 0.2), _make_result("b", 0.1)]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.mrr == 0.0

    def test_diversity_single_file(self):
        results = [
            _make_result("a", 0.9, "src/auth.py"),
            _make_result("b", 0.8, "src/auth.py"),
        ]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.diversity == 0.0

    def test_diversity_all_different_files(self):
        results = [
            _make_result("a", 0.9, "src/auth.py"),
            _make_result("b", 0.8, "src/user.py"),
        ]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.diversity == 1.0

    def test_diversity_partial(self):
        results = [
            _make_result("a", 0.9, "src/auth.py"),
            _make_result("b", 0.8, "src/auth.py"),
            _make_result("c", 0.7, "src/user.py"),
        ]
        ev = self.evaluator.evaluate_retrieval(results)
        assert 0.0 < ev.diversity < 1.0

    def test_context_relevance_with_query(self):
        results = [
            _make_result("a", 0.9, "auth/login.py", code_text="def authenticate user"),
        ]
        ev = self.evaluator.evaluate_retrieval(results, query="authenticate user")
        assert ev.context_relevance > 0.0

    def test_num_results(self):
        results = [_make_result(str(i), 0.5) for i in range(5)]
        ev = self.evaluator.evaluate_retrieval(results)
        assert ev.num_results == 5


class TestEvaluateWithGroundTruth:
    def setup_method(self):
        self.evaluator = RetrievalEvaluator(relevance_threshold=0.5)

    def test_perfect_retrieval(self):
        results = [_make_result("a", 0.9), _make_result("b", 0.8)]
        relevant = {"a", "b"}
        ev = self.evaluator.evaluate_with_ground_truth(results, relevant)
        assert ev.precision == 1.0
        assert ev.recall == 1.0

    def test_partial_retrieval(self):
        results = [_make_result("a", 0.9)]
        relevant = {"a", "b", "c"}
        ev = self.evaluator.evaluate_with_ground_truth(results, relevant)
        assert ev.precision == 1.0
        assert abs(ev.recall - 1 / 3) < 0.001

    def test_no_relevant_found(self):
        results = [_make_result("x", 0.9)]
        relevant = {"a", "b"}
        ev = self.evaluator.evaluate_with_ground_truth(results, relevant)
        assert ev.precision == 0.0
        assert ev.recall == 0.0

    def test_empty_results(self):
        ev = self.evaluator.evaluate_with_ground_truth([], {"a"})
        assert ev.precision == 0.0
        assert ev.recall == 0.0

    def test_mrr_ground_truth(self):
        results = [_make_result("x", 0.9), _make_result("a", 0.5)]
        relevant = {"a"}
        ev = self.evaluator.evaluate_with_ground_truth(results, relevant)
        assert ev.mrr == 0.5


class TestEvaluateRagasReturnsResult:
    def setup_method(self):
        self.evaluator = RetrievalEvaluator()

    @pytest.mark.asyncio
    async def test_returns_result_type(self):
        result = await self.evaluator.evaluate_ragas(
            question="test",
            answer="test answer",
            contexts=["some context"],
        )
        assert result.is_ok() or result.is_err()

    @pytest.mark.asyncio
    async def test_ragas_available_returns_ok_or_err(self):
        result = await self.evaluator.evaluate_ragas(
            question="test",
            answer="test answer",
            contexts=["some context"],
        )
        if result.is_ok():
            assert isinstance(result.ok_value, RagasEvaluation)
        else:
            assert result.err_value.code in (
                "ragas_evaluation_failed",
                "ragas_not_available",
            )
