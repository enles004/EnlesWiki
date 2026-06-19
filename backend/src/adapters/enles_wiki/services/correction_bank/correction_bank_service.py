import logging
import uuid
from datetime import datetime

from src.app.enles_wiki.services.correction_bank import CorrectionBank
from src.app.repositories.correction_repository import CorrectionRepository
from src.app.enles_wiki.provider import Provider
from src.app.enles_wiki.services.feedback_evaluator import CorrectionGenerator
from src.domain.feedback_models import CorrectionRecord
from libs.result import Error, Result, Return

logger = logging.getLogger(__name__)


class CorrectionBankService(CorrectionBank):
    def __init__(
        self,
        correction_repo: CorrectionRepository,
        embedding_provider: Provider,
        evaluator: CorrectionGenerator,
    ):
        self._repo = correction_repo
        self._embedding_provider = embedding_provider
        self._evaluator = evaluator

    async def generate_and_store(
        self,
        feedback_record_id: str,
        query: str,
        failed_answer: str,
        context: list[dict],
        issues: list[str],
        source: str = "llm_judge",
        user_correction: str | None = None,
        user_feedback_text: str = "",
        repo_id: str = "",
    ) -> Result[CorrectionRecord, Error]:
        embed_result = await self._embedding_provider.embed_query(query)
        if embed_result.is_err():
            return Return.err(
                Error(code="embedding_failed", message="Failed to embed query")
            )
        query_embedding = embed_result.ok_value

        if user_correction:
            correct_answer = user_correction
            error_analysis = "User-provided correction"
            failure_type = "user_corrected"
            retrieval_gaps: list[str] = []
            confidence = 0.9
            verified = True
        else:
            from src.domain.feedback_models import FeedbackRecord, LLMEvalResult

            temp_record = FeedbackRecord(
                id=feedback_record_id,
                query=query,
                answer=failed_answer,
                llm_eval=LLMEvalResult(issues=issues),
            )
            correction_data = await self._evaluator.generate_correction(
                temp_record, context, user_feedback_text
            )
            if not correction_data:
                return Return.err(
                    Error(
                        code="correction_generation_failed",
                        message="LLM failed to generate correction",
                    )
                )
            correct_answer = correction_data.get("correct_answer", "")
            error_analysis = correction_data.get("error_analysis", "")
            failure_type = correction_data.get("failure_type", "unknown")
            retrieval_gaps = correction_data.get("retrieval_gaps", [])
            confidence = 0.5
            verified = False

        record = CorrectionRecord(
            id=str(uuid.uuid4()),
            feedback_id=feedback_record_id,
            repo_id=repo_id,
            query_embedding=query_embedding,
            original_query=query,
            failed_answer=failed_answer,
            error_analysis=error_analysis,
            correct_answer=correct_answer,
            failure_type=failure_type,
            retrieval_gaps=retrieval_gaps,
            source=source,
            confidence=confidence,
            verified=verified,
            created_at=datetime.utcnow(),
        )

        await self._repo.add(record)
        logger.info(f"Stored correction {record.id} for query: {query[:50]}...")
        return Return.ok(record)

    async def find_similar_corrections(
        self, query: str, top_k: int = 3
    ) -> list[CorrectionRecord]:
        embed_result = await self._embedding_provider.embed_query(query)
        if embed_result.is_err():
            logger.warning("Failed to embed query for correction lookup")
            return []

        corrections = await self._repo.search_similar(
            query_embedding=embed_result.ok_value,
            top_k=top_k,
            min_confidence=0.5,
            min_similarity=0.8,
        )

        for c in corrections:
            await self._repo.increment_usage(c.id)

        return corrections

    async def format_corrections_as_context(
        self, corrections: list[CorrectionRecord]
    ) -> str:
        if not corrections:
            return ""

        parts = ["[Previously, similar queries had these issues:]"]
        for c in corrections:
            parts.append(f'- Query: "{c.original_query}"')
            parts.append(f"  Failed because: {c.error_analysis}")
            parts.append(f"  Correct approach: {c.correct_answer}")
            parts.append("")

        return "\n".join(parts)
