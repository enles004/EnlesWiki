import logging
import uuid
from datetime import datetime

from src.app.enles_wiki.services.feedback_evaluator import FeedbackEvaluator
from src.app.enles_wiki.services.ragas_evaluator import RAGASEvaluator
from src.domain.feedback_models import FeedbackRecord, LLMEvalResult
from libs.result import Error, Result, Return

logger = logging.getLogger(__name__)

_NEEDS_CORRECTION_THRESHOLD = 0.6


class RAGASFeedbackEvaluator(FeedbackEvaluator):
    def __init__(self, ragas_evaluator: RAGASEvaluator):
        self._ragas_evaluator = ragas_evaluator

    async def evaluate(
        self,
        query: str,
        answer: str,
        context: list[dict],
        mode: str = "fast",
    ) -> Result[FeedbackRecord, Error]:
        contexts = [c.get("content", c.get("text", str(c))) for c in context]
        issues: list[str] = []
        faithfulness = 0.5
        answer_relevancy = 0.5
        eval_succeeded = False

        try:
            eval_result = await self._ragas_evaluator.evaluate_retrieval_quality(
                question=query,
                answer=answer,
                contexts=contexts,
            )
            if eval_result.is_ok():
                eval_succeeded = True
                quality = eval_result.ok_value
                faithfulness = quality.faithfulness
                answer_relevancy = quality.answer_relevancy

                if faithfulness < 0.5:
                    issues.append(
                        f"low faithfulness ({faithfulness:.2f}): answer contains claims not supported by context"
                    )
                if answer_relevancy < 0.5:
                    issues.append(
                        f"low answer relevancy ({answer_relevancy:.2f}): answer does not address the query"
                    )
            else:
                logger.warning(
                    "RAGAS evaluation failed (%s), using fallback scores",
                    eval_result.err_value.code,
                )
        except Exception as e:
            logger.warning("RAGAS evaluation exception: %s", e)

        composite = faithfulness * 0.5 + answer_relevancy * 0.5

        llm_eval = LLMEvalResult(
            faithfulness=faithfulness,
            relevance=answer_relevancy,
            completeness=0.5,
            composite_score=round(composite, 3),
            issues=issues,
        )

        # Fallback scores are guesses, not evidence — flagging a correction on
        # them would generate garbage that poisons the correction bank.
        needs_correction = eval_succeeded and composite < _NEEDS_CORRECTION_THRESHOLD

        record = FeedbackRecord(
            id=str(uuid.uuid4()),
            query=query,
            answer=answer,
            context_used=context,
            llm_eval=llm_eval,
            needs_correction=needs_correction,
            correction_status="pending" if needs_correction else "none",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        return Return.ok(record)
