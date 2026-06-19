from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from libs.result import Error, Result


class ContextEvaluation(BaseModel):
    context_precision: float = 0.0
    context_recall: float = 0.0
    relevance_scores: list[float] = Field(default_factory=list)
    coverage_gaps: list[str] = Field(default_factory=list)


class AnswerEvaluation(BaseModel):
    faithfulness: float = 0.0
    answer_relevancy: float = 0.0
    unsupported_claims: list[str] = Field(default_factory=list)


class RetrievalQualityEvaluation(BaseModel):
    faithfulness: float = 0.0
    answer_relevancy: float = 0.0
    context_precision: float = 0.0
    context_recall: float = 0.0


class RAGASEvaluator(ABC):
    @abstractmethod
    async def evaluate_context(
        self, query: str, context: list[dict]
    ) -> Result[ContextEvaluation, Error]:
        pass

    @abstractmethod
    async def evaluate_answer(
        self, query: str, answer: str, context: list[dict]
    ) -> Result[AnswerEvaluation, Error]:
        pass

    @abstractmethod
    async def evaluate_retrieval_quality(
        self,
        question: str,
        answer: str,
        contexts: list[str],
        ground_truth: str = "",
    ) -> Result[RetrievalQualityEvaluation, Error]:
        pass
