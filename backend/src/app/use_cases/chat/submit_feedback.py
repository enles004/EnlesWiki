import logging
import uuid
from dataclasses import dataclass

from libs.result import Result, Return, Error

logger = logging.getLogger(__name__)


@dataclass
class SubmitFeedbackCommand:
    user_id: str
    repo_id: str
    query: str
    answer: str
    feedback: str
    comment: str | None = None
    message_id: str | None = None
    session_id: str | None = None
    correction: str | None = None


@dataclass
class FeedbackResult:
    id: str
    feedback: str
    correction_generated: bool = False


class SubmitFeedbackUseCase:
    def __init__(self, unit_of_work):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: SubmitFeedbackCommand
    ) -> Result[FeedbackResult, Error]:
        logger.info(
            f"Submitting feedback for user {command.user_id} on repo {command.repo_id}: {command.feedback}"
        )

        async with self.unit_of_work as uow:
            has_access = await uow.repo_repository.validate_user_access(
                command.repo_id, command.user_id
            )
            if not has_access:
                return Return.err(
                    Error(
                        code="repo_access_denied",
                        message="You do not have access to this repository",
                    )
                )

            if command.feedback not in ["upvote", "downvote"]:
                return Return.err(
                    Error(
                        code="invalid_feedback_type",
                        message="Feedback must be 'upvote' or 'downvote'",
                    )
                )

            try:
                from src.domain.feedback_models import (
                    FeedbackRecord,
                    UserFeedbackData,
                )

                user_fb = UserFeedbackData(
                    vote=command.feedback,
                    text=command.comment,
                    correction=command.correction,
                )

                needs_correction = (
                    command.feedback == "downvote" or command.correction is not None
                )

                record = FeedbackRecord(
                    id=uuid.uuid4().hex,
                    message_id=command.message_id or "",
                    session_id=command.session_id or "",
                    repo_id=command.repo_id,
                    user_id=command.user_id,
                    query=command.query,
                    answer=command.answer,
                    user_feedback=user_fb,
                    needs_correction=needs_correction,
                    correction_status="pending" if needs_correction else "none",
                )

                if uow.feedback_repository:
                    await uow.feedback_repository.add(record)

                correction_generated = False
                if needs_correction:
                    from src.adapters.services.workers.celery.task_queues.learning_task_queue import (
                        generate_correction_task,
                    )

                    generate_correction_task.delay(
                        feedback_record_id=record.id,
                        query=command.query,
                        failed_answer=command.answer,
                        context=[],
                        issues=(
                            ["user_downvote"] if command.feedback == "downvote" else []
                        ),
                        repo_id=command.repo_id,
                        source="user_feedback",
                        user_correction=command.correction,
                        user_feedback_text=command.comment or "",
                    )
                    correction_generated = True

                return Return.ok(
                    FeedbackResult(
                        id=record.id,
                        feedback=command.feedback,
                        correction_generated=correction_generated,
                    )
                )

            except Exception as e:
                logger.error(f"Failed to submit feedback: {e}")
                return Return.err(Error(message=str(e), code="feedback_submit_failed"))
