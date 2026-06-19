import logging
from typing import Any, Dict

from src.adapters.services.workers.celery.celery_worker import worker
from src.adapters.services.workers.celery.task_names import update_summary
from src.app.enles_wiki.generator import Generator
from src.app.repositories.chat_history_repository import ChatHistoryRepository
from src.app.services.memory_service import MemoryService
from src.domain.chat_models import ChatMessage

logger = logging.getLogger(__name__)


class MongoMemoryService(MemoryService):
    def __init__(
        self,
        chat_history_repo: ChatHistoryRepository,
        generator: Generator,
        vector_storage=None,
        embedding_provider=None,
        memory_client: Any = None,
    ):
        self.chat_history_repo = chat_history_repo
        self.generator = generator
        self.vector_storage = vector_storage
        self.embedding_provider = embedding_provider
        self.memory_client = memory_client

    async def get_short_term_memory(
            self, session_id: str, k: int = 5
    ) -> list[ChatMessage]:
        messages = await self.chat_history_repo.get_messages_by_session(session_id)
        logger.info(
            f"DEBUG: MongoMemoryService.get_short_term_memory session_id={session_id} found {len(messages)} messages"
        )
        return messages[-k:] if messages else []

    async def get_memory_context(
        self,
        session_id: str,
        query: str | None = None,
        project_id: str | None = None,
    ) -> Dict[str, Any]:
        logger.info(
            f"DEBUG: MongoMemoryService.get_memory_context called for session_id={session_id}"
        )
        session = await self.chat_history_repo.get_session(session_id)
        if not session:
            logger.warning(f"DEBUG: Session {session_id} NOT FOUND in MongoMemoryService")
            return {"history": [], "summary": None, "cross_session": []}

        history = await self.get_short_term_memory(session_id)

        ctx: Dict[str, Any] = {"history": history, "summary": session.summary, "cross_session": []}

        if self.memory_client:
            try:
                async with self.memory_client as mem:
                    nams_context = await mem.get_context(
                        query=query or "", 
                        session_id=session_id
                    )
                    if nams_context:
                        ctx["entities_text"] = nams_context
            except Exception as e:
                logger.warning("neo4j-agent-memory context lookup failed: %s", e)

        if query and self.vector_storage and self.embedding_provider and project_id:
            try:
                cross = await self._search_cross_session(
                    query=query,
                    project_id=project_id,
                    exclude_session_id=session_id,
                    top_k=3,
                )
                ctx["cross_session"] = cross
            except Exception as e:
                logger.warning("Cross-session search failed: %s", e)

        return ctx

    async def _search_cross_session(
        self,
        query: str,
        project_id: str,
        exclude_session_id: str,
        top_k: int = 3,
    ) -> list[dict]:
        from qdrant_client.http.models import Filter, FieldCondition, MatchValue

        embed_result = await self.embedding_provider.embed_query(query)
        if not embed_result.is_ok():
            return []

        results = await self.vector_storage.search(
            collection_name="chat_memories",
            query_vector=embed_result.ok_value,
            limit=top_k + 5,
            query_filter=Filter(
                must=[
                    FieldCondition(
                        key="project_id",
                        match=MatchValue(value=project_id),
                    ),
                ],
                must_not=[
                    FieldCondition(
                        key="session_id",
                        match=MatchValue(value=exclude_session_id),
                    ),
                ],
            ),
        )

        results.sort(key=lambda r: r.get("score", 0), reverse=True)
        formatted = []
        for r in results:
            if r.get("score", 0) < 0.7:
                continue
            metadata = r.get("metadata", {}) or {}
            formatted.append({
                "session_id": metadata.get("session_id"),
                "role": metadata.get("role", "assistant"),
                "content": metadata.get("content", ""),
                "relevance": r.get("score", 0),
            })
            if len(formatted) >= top_k:
                break
        return formatted

    async def update_summary(self, session_id: str) -> None:
        try:
            worker.send_task(
                update_summary,
                args=[session_id],
                queue="summary_queue",
            )
            logger.info(f"Dispatched async memory summary update for session {session_id}")
        except Exception as e:
            logger.error(f"Failed to dispatch async memory summary: {e}")
