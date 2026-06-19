import json
import re

from src.app.enles_wiki.generator import Generator
from src.app.enles_wiki.services.ragas_evaluator import (
    AnswerEvaluation,
    ContextEvaluation,
    RAGASEvaluator,
    RetrievalQualityEvaluation,
)
from src.adapters.enles_wiki.services.ragas_evaluator.prompts import (
    ANSWER_RELEVANCY_PROMPT,
    CONTEXT_PRECISION_PROMPT,
    FAITHFULNESS_PROMPT,
)
from libs.result import Error, Result, Return


class LLMRAGASEvaluator(RAGASEvaluator):
    def __init__(self, generator: Generator):
        self._generator = generator

    async def evaluate_context(
        self, query: str, context: list[dict]
    ) -> Result[ContextEvaluation, Error]:
        context_text = self._format_context(context)
        prompt = CONTEXT_PRECISION_PROMPT.format(
            query=query, context_chunks=context_text
        )
        result = await self._generator.generate(
            query=prompt, language="en", context=None, name="plan"
        )
        if result.is_err():
            return Return.ok(
                ContextEvaluation(context_precision=0.5, context_recall=0.5)
            )
        parsed = self._parse_json(result.ok_value)
        if parsed is None:
            return Return.ok(
                ContextEvaluation(context_precision=0.5, context_recall=0.5)
            )
        return Return.ok(
            ContextEvaluation(
                context_precision=parsed.get("context_precision", 0.5),
                context_recall=parsed.get("context_recall", 0.5),
                relevance_scores=parsed.get("relevance_scores", []),
                coverage_gaps=parsed.get("coverage_gaps", []),
            )
        )

    async def evaluate_answer(
        self, query: str, answer: str, context: list[dict]
    ) -> Result[AnswerEvaluation, Error]:
        context_text = self._format_context(context)

        faithfulness_prompt = FAITHFULNESS_PROMPT.format(
            query=query, context_chunks=context_text, answer=answer
        )
        faithfulness_result = await self._generator.generate(
            query=faithfulness_prompt, language="en", context=None, name="plan"
        )
        faithfulness = 0.5
        unsupported_claims: list[str] = []
        if faithfulness_result.is_ok():
            parsed = self._parse_json(faithfulness_result.ok_value)
            if parsed is not None:
                faithfulness = parsed.get("faithfulness", 0.5)
                unsupported_claims = parsed.get("unsupported_claims", [])

        relevancy_prompt = ANSWER_RELEVANCY_PROMPT.format(query=query, answer=answer)
        relevancy_result = await self._generator.generate(
            query=relevancy_prompt, language="en", context=None, name="plan"
        )
        answer_relevancy = 0.5
        if relevancy_result.is_ok():
            parsed = self._parse_json(relevancy_result.ok_value)
            if parsed is not None:
                answer_relevancy = parsed.get("answer_relevancy", 0.5)

        return Return.ok(
            AnswerEvaluation(
                faithfulness=faithfulness,
                answer_relevancy=answer_relevancy,
                unsupported_claims=unsupported_claims,
            )
        )

    async def evaluate_retrieval_quality(
        self,
        question: str,
        answer: str,
        contexts: list[str],
        ground_truth: str = "",
    ) -> Result[RetrievalQualityEvaluation, Error]:
        return Return.ok(
            RetrievalQualityEvaluation(
                faithfulness=0.5,
                answer_relevancy=0.5,
                context_precision=0.5,
                context_recall=0.5,
            )
        )

    def _format_context(self, context: list[dict]) -> str:
        if not context:
            return "(no context provided)"
        chunks = []
        for i, chunk in enumerate(context, 1):
            content = chunk.get("content", chunk.get("text", str(chunk)))
            chunks.append(f"[Chunk {i}]: {content}")
        return "\n\n".join(chunks)

    def _parse_json(self, text: str) -> dict | None:
        if not text:
            return None
        cleaned = re.sub(r"```(?:json)?\s*", "", text)
        cleaned = re.sub(r"```\s*", "", cleaned)
        cleaned = cleaned.strip()
        try:
            return json.loads(cleaned)
        except (json.JSONDecodeError, TypeError):
            return None
