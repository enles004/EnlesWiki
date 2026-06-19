from src.app.enles_wiki.services.ragas_evaluator import (
    AnswerEvaluation,
    ContextEvaluation,
    RAGASEvaluator,
    RetrievalQualityEvaluation,
)
from src.adapters.enles_wiki.retrieval.retrieval_evaluator import RetrievalEvaluator
from libs.result import Error, Result, Return


class RAGASRetrievalEvaluator(RAGASEvaluator):
    def __init__(
        self, retrieval_evaluator: RetrievalEvaluator, llm=None, embeddings=None
    ):
        self._evaluator = retrieval_evaluator
        self._llm = llm
        self._embeddings = embeddings

    async def evaluate_context(
        self, query: str, context: list[dict]
    ) -> Result[ContextEvaluation, Error]:
        contexts = [c.get("content", c.get("text", str(c))) for c in context]
        result = await self._evaluator.evaluate_ragas(
            question=query,
            answer="",
            contexts=contexts,
            llm=self._llm,
            embeddings=self._embeddings,
        )
        if result.is_err():
            return Return.ok(
                ContextEvaluation(context_precision=0.5, context_recall=0.5)
            )
        ragas_eval = result.ok_value
        return Return.ok(
            ContextEvaluation(
                context_precision=ragas_eval.context_precision,
                context_recall=ragas_eval.context_recall,
            )
        )

    async def evaluate_answer(
        self, query: str, answer: str, context: list[dict]
    ) -> Result[AnswerEvaluation, Error]:
        contexts = [c.get("content", c.get("text", str(c))) for c in context]
        result = await self._evaluator.evaluate_ragas(
            question=query,
            answer=answer,
            contexts=contexts,
            llm=self._llm,
            embeddings=self._embeddings,
        )
        if result.is_err():
            return Return.ok(AnswerEvaluation(faithfulness=0.5, answer_relevancy=0.5))
        ragas_eval = result.ok_value
        return Return.ok(
            AnswerEvaluation(
                faithfulness=ragas_eval.faithfulness,
                answer_relevancy=ragas_eval.answer_relevancy,
            )
        )

    async def evaluate_retrieval_quality(
        self,
        question: str,
        answer: str,
        contexts: list[str],
        ground_truth: str = "",
    ) -> Result[RetrievalQualityEvaluation, Error]:
        result = await self._evaluator.evaluate_ragas(
            question=question,
            answer=answer,
            contexts=contexts,
            ground_truth=ground_truth,
            llm=self._llm,
            embeddings=self._embeddings,
        )
        if result.is_err():
            return result
        ragas_eval = result.ok_value
        return Return.ok(
            RetrievalQualityEvaluation(
                faithfulness=ragas_eval.faithfulness,
                answer_relevancy=ragas_eval.answer_relevancy,
                context_precision=ragas_eval.context_precision,
                context_recall=ragas_eval.context_recall,
            )
        )
