import json
import logging
import re
import uuid
from datetime import datetime

from src.app.enles_wiki.generator import Generator
from src.app.enles_wiki.services.feedback_evaluator import (
    CorrectionGenerator,
    FeedbackEvaluator,
)
from src.domain.feedback_models import FeedbackRecord, LLMEvalResult
from src.adapters.enles_wiki.services.feedback_evaluator.prompts import (
    COMPLETENESS_PROMPT,
    CORRECTION_GENERATION_PROMPT,
    FAST_EVAL_PROMPT,
)
from libs.result import Error, Result, Return

logger = logging.getLogger(__name__)


class LLMFeedbackEvaluator(FeedbackEvaluator, CorrectionGenerator):
    def __init__(self, generator: Generator):
        self._generator = generator

    async def evaluate(
        self,
        query: str,
        answer: str,
        context: list[dict],
        mode: str = "fast",
    ) -> Result[FeedbackRecord, Error]:
        context_text = self._format_context(context)

        if mode == "fast":
            eval_result = await self._eval_fast(query, answer, context_text)
        else:
            eval_result = await self._eval_thinking(query, answer, context_text)

        composite = (
            eval_result.faithfulness * 0.4
            + eval_result.relevance * 0.3
            + eval_result.completeness * 0.3
        )
        eval_result.composite_score = round(composite, 3)

        record = FeedbackRecord(
            id=str(uuid.uuid4()),
            query=query,
            answer=answer,
            context_used=context,
            llm_eval=eval_result,
            needs_correction=composite < 0.6,
            correction_status="pending" if composite < 0.6 else "none",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        return Return.ok(record)

    async def _eval_fast(
        self, query: str, answer: str, context_text: str
    ) -> LLMEvalResult:
        prompt = FAST_EVAL_PROMPT.format(
            query=query, answer=answer, context_chunks=context_text
        )
        result = await self._generator.generate(
            query=prompt, language="en", context=None, name="plan"
        )
        if result.is_ok():
            parsed = self._parse_json(result.ok_value)
            if parsed:
                return LLMEvalResult(
                    faithfulness=parsed.get("faithfulness", 0.5),
                    relevance=parsed.get("relevance", 0.5),
                    completeness=0.5,
                    issues=parsed.get("issues", []),
                )
        return LLMEvalResult(faithfulness=0.5, relevance=0.5, completeness=0.5)

    async def _eval_thinking(
        self, query: str, answer: str, context_text: str
    ) -> LLMEvalResult:
        fast_result = await self._eval_fast(query, answer, context_text)

        completeness_prompt = COMPLETENESS_PROMPT.format(
            query=query, answer=answer, context_chunks=context_text
        )
        comp_result = await self._generator.generate(
            query=completeness_prompt, language="en", context=None, name="plan"
        )
        if comp_result.is_ok():
            parsed = self._parse_json(comp_result.ok_value)
            if parsed:
                fast_result.completeness = parsed.get("completeness", 0.5)
                if parsed.get("issues"):
                    fast_result.issues.extend(parsed["issues"])

        return fast_result

    async def generate_correction(
        self,
        feedback_record: FeedbackRecord,
        context: list[dict],
        user_feedback_text: str = "",
    ) -> dict | None:
        context_text = self._format_context(context)
        issues = feedback_record.llm_eval.issues if feedback_record.llm_eval else []
        prompt = CORRECTION_GENERATION_PROMPT.format(
            query=feedback_record.query,
            failed_answer=feedback_record.answer,
            error_analysis="; ".join(issues),
            context_chunks=context_text,
            user_feedback=user_feedback_text or "No user feedback provided.",
        )
        result = await self._generator.generate(
            query=prompt, language="en", context=None, name="plan"
        )
        if result.is_ok():
            return self._parse_json(result.ok_value)
        return None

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
