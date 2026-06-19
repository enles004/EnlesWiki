import logging
import math
from dataclasses import dataclass
from typing import Optional

from libs.result import Result, Return, Error, Err

from src.domain.models import SearchResult

logger = logging.getLogger(__name__)

try:
    from ragas import evaluate
    from ragas.dataset_schema import EvaluationDataset, SingleTurnSample
    from ragas.metrics._faithfulness import Faithfulness
    from ragas.metrics._answer_relevance import AnswerRelevancy
    from ragas.metrics._context_precision import ContextPrecision
    from ragas.metrics._context_recall import ContextRecall

    RAGAS_AVAILABLE = True
except ImportError:
    RAGAS_AVAILABLE = False


@dataclass
class RetrievalEvaluation:
    """Evaluation metrics for a retrieval result set.

    Attributes:
        precision: Fraction of retrieved results that are relevant
        recall: Fraction of relevant items that were retrieved
        ndcg: Normalized Discounted Cumulative Gain
        mrr: Mean Reciprocal Rank
        diversity: File-path diversity score
        context_relevance: Estimated relevance of context to query
        num_results: Total number of results evaluated
    """

    precision: float = 0.0
    recall: float = 0.0
    ndcg: float = 0.0
    mrr: float = 0.0
    diversity: float = 0.0
    context_relevance: float = 0.0
    num_results: int = 0

    def to_dict(self) -> dict:
        """Convert metrics to dictionary.

        Returns:
            Dictionary of metric names to values
        """
        return {
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "ndcg": round(self.ndcg, 4),
            "mrr": round(self.mrr, 4),
            "diversity": round(self.diversity, 4),
            "context_relevance": round(self.context_relevance, 4),
            "num_results": self.num_results,
        }


@dataclass
class RagasEvaluation:
    """Full Ragas evaluation result.

    Attributes:
        faithfulness: How faithful the answer is to the context
        answer_relevancy: How relevant the answer is to the question
        context_precision: Precision of retrieved context
        context_recall: Recall of retrieved context
    """

    faithfulness: float = 0.0
    answer_relevancy: float = 0.0
    context_precision: float = 0.0
    context_recall: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dictionary.

        Returns:
            Dictionary of metric names to values
        """
        return {
            "faithfulness": round(self.faithfulness, 4),
            "answer_relevancy": round(self.answer_relevancy, 4),
            "context_precision": round(self.context_precision, 4),
            "context_recall": round(self.context_recall, 4),
        }


class RetrievalEvaluator:
    """Evaluates retrieval quality using built-in metrics + Ragas v0.4.

    Built-in metrics (precision, NDCG, MRR, diversity) always available.
    Ragas metrics require the `ragas` library + LLM connection.

    Args:
        relevance_threshold: Score above which a result is considered relevant
    """

    def __init__(self, relevance_threshold: float = 0.5):
        self._threshold = relevance_threshold

    def evaluate_retrieval(
        self,
        results: list,
        query: str = "",
    ) -> RetrievalEvaluation:
        """Evaluate retrieval quality using built-in metrics.

        Args:
            results: List of SearchResult objects
            query: Original query string

        Returns:
            RetrievalEvaluation with computed metrics
        """
        if not results:
            return RetrievalEvaluation()

        scores = [r.score for r in results]

        return RetrievalEvaluation(
            precision=self._compute_precision(scores),
            recall=0.0,
            ndcg=self._compute_ndcg(scores),
            mrr=self._compute_mrr(scores),
            diversity=self._compute_diversity(results),
            context_relevance=self._compute_context_relevance(results, query),
            num_results=len(results),
        )

    def evaluate_with_ground_truth(
        self,
        results: list,
        relevant_ids: set[str],
    ) -> RetrievalEvaluation:
        """Evaluate retrieval against known relevant document IDs.

        Args:
            results: List of SearchResult objects
            relevant_ids: Set of node_ids that are truly relevant

        Returns:
            RetrievalEvaluation with precision and recall against ground truth
        """
        if not results:
            return RetrievalEvaluation()

        scores = [r.score for r in results]
        retrieved_ids = {r.node_id for r in results}

        true_positives = retrieved_ids & relevant_ids
        precision = len(true_positives) / len(retrieved_ids) if retrieved_ids else 0.0
        recall = len(true_positives) / len(relevant_ids) if relevant_ids else 0.0

        return RetrievalEvaluation(
            precision=precision,
            recall=recall,
            ndcg=self._compute_ndcg(scores),
            mrr=self._compute_mrr_ground_truth(results, relevant_ids),
            diversity=self._compute_diversity(results),
            num_results=len(results),
        )

    async def evaluate_ragas(
        self,
        question: str,
        answer: str,
        contexts: list[str],
        ground_truth: str = "",
        llm=None,
        embeddings=None,
    ) -> Result[RagasEvaluation, Error]:
        """Evaluate RAG pipeline using Ragas v0.4 framework.

        Requires the `ragas` library installed and an LLM connection.

        Args:
            question: The user query
            answer: Generated answer from the RAG pipeline
            contexts: Retrieved context passages
            ground_truth: Expected answer (needed for context_recall)
            llm: LangChain LLM for ragas evaluation
            embeddings: LangChain embeddings for ragas

        Returns:
            Result with RagasEvaluation, or Err if ragas unavailable
        """
        if not RAGAS_AVAILABLE:
            return Err(
                Error(
                    code="ragas_not_available",
                    message="ragas library is not installed. Install with: pip install ragas",
                )
            )

        try:
            sample = SingleTurnSample(
                user_input=question,
                response=answer,
                retrieved_contexts=contexts,
            )
            if ground_truth:
                sample.reference = ground_truth

            # strictness=1: each extra completion is a separate provider
            # round-trip (DeepSeek rejects n>1), so the default of 3 triples
            # the cost of every background evaluation for marginal precision.
            metrics = [Faithfulness(), AnswerRelevancy(strictness=1)]
            if ground_truth:
                metrics.extend([ContextPrecision(), ContextRecall()])

            dataset = EvaluationDataset(samples=[sample])

            result = evaluate(
                dataset=dataset,
                metrics=metrics,
                llm=llm,
                embeddings=embeddings,
                show_progress=False,
            )

            scores = result.scores[0] if result.scores else {}

            return Return.ok(
                RagasEvaluation(
                    faithfulness=_safe_float(scores.get("faithfulness", 0.0)),
                    answer_relevancy=_safe_float(scores.get("answer_relevancy", 0.0)),
                    context_precision=_safe_float(scores.get("context_precision", 0.0)),
                    context_recall=_safe_float(scores.get("context_recall", 0.0)),
                )
            )
        except Exception as e:
            return Err(
                Error(
                    code="ragas_evaluation_failed",
                    message=f"Ragas evaluation failed: {e}",
                )
            )

    def _compute_precision(self, scores: list[float]) -> float:
        if not scores:
            return 0.0
        relevant = sum(1 for s in scores if s >= self._threshold)
        return relevant / len(scores)

    def _compute_ndcg(self, scores: list[float]) -> float:
        if not scores:
            return 0.0
        dcg = sum(s / _log2(i + 2) for i, s in enumerate(scores))
        idcg = sum(s / _log2(i + 2) for i, s in enumerate(sorted(scores, reverse=True)))
        if idcg == 0:
            return 0.0
        return min(dcg / idcg, 1.0)

    def _compute_mrr(self, scores: list[float]) -> float:
        for i, score in enumerate(scores):
            if score >= self._threshold:
                return 1.0 / (i + 1)
        return 0.0

    def _compute_mrr_ground_truth(self, results: list, relevant_ids: set[str]) -> float:
        for i, res in enumerate(results):
            if res.node_id in relevant_ids:
                return 1.0 / (i + 1)
        return 0.0

    def _compute_diversity(self, results: list) -> float:
        if not results:
            return 0.0
        file_counts: dict[str, int] = {}
        for r in results:
            fp = r.file_path or "__empty__"
            file_counts[fp] = file_counts.get(fp, 0) + 1
        if len(file_counts) == 1:
            return 0.0
        n = len(results)
        entropy = -sum((c / n) * _log2(c / n) for c in file_counts.values())
        max_entropy = _log2(len(file_counts))
        if max_entropy == 0:
            return 0.0
        return entropy / max_entropy

    def _compute_context_relevance(self, results: list, query: str) -> float:
        if not query or not results:
            return 0.0
        q_tokens = set(query.lower().split())
        total_overlap = 0
        for r in results:
            content = (
                f"{r.code_text} {r.file_path} {r.metadata.get('name', '')}"
            ).lower()
            content_tokens = set(content.split())
            total_overlap += len(q_tokens & content_tokens)
        avg_overlap = total_overlap / len(results)
        return min(avg_overlap / max(len(q_tokens), 1), 1.0)


def _safe_float(value) -> float:
    if value is None:
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _log2(x: float) -> float:
    if x <= 0:
        return 0.0
    return math.log2(x)
