import logging

from src.adapters.services.workers.celery.celery_worker import worker
from src.adapters.services.workers.celery.task_names import update_summary
from src.dependencies import get_chat_history_repository, get_enles_generator

logger = logging.getLogger(__name__)


@worker.task(
    name=update_summary,
    bind=True,
    queue="ingestion_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 5},
)
def update_session_summary_task(self, session_id: str):
    logger.info(f"Starting async summary update for session {session_id}")
    import asyncio

    async def _run():
        try:
            repo = get_chat_history_repository()
            generator = get_enles_generator()

            session = await repo.get_session(session_id)
            if not session:
                logger.warning(f"Session {session_id} not found during async summary.")
                return

            messages = await repo.get_messages_by_session(session_id)
            if not messages:
                return

            current_summary = session.summary or "No summary available."

            conversation_text = ""
            for msg in messages[-10:]:
                role = "User" if msg.role == "user" else "Assistant"
                conversation_text += f"{role}: {msg.content}\n"

            prompt = f"""
            Task: Update the context summary for this conversation.

            Current summary:
            {current_summary}

            Recent conversation:
            {conversation_text}

            Requirements:
            1. Retain important information about the project, technology, or issues being discussed.
            2. Remove redundant details and social pleasantries.
            3. Update with the latest decisions or status.
            4. **CRITICAL**: The output summary MUST be in the same language as the "Recent conversation" text (e.g., if conversation is Vietnamese, summary must be Vietnamese).
            5. Output only the new concise summary content (max 200 words).
            """

            response = await generator.generate(query=prompt, name="answer")

            if response.is_ok():
                new_summary = response.ok_value
                if new_summary:
                    session.summary = new_summary
                    await repo.update_session(session)
                    logger.info(
                        f"Successfully updated summary for session {session_id}"
                    )
            else:
                logger.error(f"Failed to generate summary: {response.err_value}")

        except Exception as e:
            logger.error(f"Error in async summary task: {e}")

    asyncio.run(_run())
