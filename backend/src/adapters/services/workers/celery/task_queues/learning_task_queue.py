import asyncio
import logging

from src.adapters.services.workers.celery.celery_worker import worker
from src.adapters.services.workers.celery.task_names import (
    evaluate_answer,
    generate_correction,
)
from src.app.enles_wiki.services.usage_context import set_usage_context
from src.dependencies import (
    get_feedback_repository,
    get_correction_repository,
    get_feedback_evaluator,
    get_correction_bank,
)

logger = logging.getLogger(__name__)


@worker.task(
    name=evaluate_answer,
    bind=True,
    queue="learning_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 10},
)
def evaluate_answer_task(
    self,
    query: str,
    answer: str,
    context: list[dict],
    message_id: str,
    session_id: str,
    repo_id: str,
    user_id: str = "",
    mode: str = "fast",
):
    logger.info(f"Evaluating answer for query: {query[:50]}...")

    async def _run():
        set_usage_context(repo_id=repo_id)
        evaluator = get_feedback_evaluator()
        result = await evaluator.evaluate(query, answer, context, mode=mode)
        if result.is_err():
            logger.error(f"Evaluation failed: {result.err_value.message}")
            return

        record = result.ok_value
        record.message_id = message_id
        record.session_id = session_id
        record.repo_id = repo_id
        record.user_id = user_id

        feedback_repo = get_feedback_repository()
        await feedback_repo.add(record)

        if record.needs_correction:
            generate_correction_task.delay(
                feedback_record_id=record.id,
                query=query,
                failed_answer=answer,
                context=context,
                issues=record.llm_eval.issues if record.llm_eval else [],
                repo_id=repo_id,
                source="llm_judge",
            )
            logger.info(f"Flagged for correction: {record.id}")

    asyncio.run(_run())


@worker.task(
    name=generate_correction,
    bind=True,
    queue="learning_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 10},
)
def generate_correction_task(
    self,
    feedback_record_id: str,
    query: str,
    failed_answer: str,
    context: list[dict],
    issues: list[str],
    repo_id: str = "",
    source: str = "llm_judge",
    user_correction: str | None = None,
    user_feedback_text: str = "",
):
    logger.info(f"Generating correction for feedback: {feedback_record_id}")

    async def _run():
        set_usage_context(repo_id=repo_id)
        bank = get_correction_bank()
        result = await bank.generate_and_store(
            feedback_record_id=feedback_record_id,
            query=query,
            failed_answer=failed_answer,
            context=context,
            issues=issues,
            source=source,
            user_correction=user_correction,
            user_feedback_text=user_feedback_text,
            repo_id=repo_id,
        )
        if result.is_ok():
            logger.info(f"Correction stored: {result.ok_value.id}")
        else:
            logger.error(f"Correction failed: {result.err_value.message}")

        feedback_repo = get_feedback_repository()
        fb = await feedback_repo.get(feedback_record_id)
        if fb:
            fb.correction_status = "generated" if result.is_ok() else "failed"
            await feedback_repo.update(fb)

    asyncio.run(_run())
