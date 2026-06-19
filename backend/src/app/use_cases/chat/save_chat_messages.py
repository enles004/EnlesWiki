import logging
import uuid
from dataclasses import dataclass, field
from typing import Optional

from libs.datetime import get_now
from libs.result import Result, Return, Error
from typing import Any
from src.adapters.storage.qdrant import QdrantStorage
from src.app.enles_wiki.provider import Provider
from src.app.services.unit_of_work import UnitOfWork
from config import get_config_main

logger = logging.getLogger(__name__)


@dataclass
class SaveChatMessagesCommand:
    """Command to persist a user/assistant exchange in chat history."""

    session_id: str
    query: str
    answer: str
    context: list = field(default_factory=list)
    diagrams: list = field(default_factory=list)
    project_id: str = ""


class SaveChatMessagesUseCase:
    """
    Persists a user query and the corresponding assistant answer to chat history.
    """

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        vector_storage: Optional[QdrantStorage] = None,
        embedding_provider: Optional[Provider] = None,
        memory_client: Optional[Any] = None,
    ):
        self.unit_of_work = unit_of_work
        self.vector_storage = vector_storage
        self.embedding_provider = embedding_provider
        self.memory_client = memory_client
        config = get_config_main()
        self._vector_dimension = config.qdrant.vector_dimension

    async def execute(self, command: SaveChatMessagesCommand) -> Result[None, Error]:
        """
        Save user and assistant messages for a completed exchange.

        Args:
            command: SaveChatMessagesCommand with session, query, answer, context, diagrams.

        Returns:
            Result[None, Error]
        """
        try:
            async with self.unit_of_work as uow:
                await uow.chat_history_repository.add_user_message(
                    session_id=command.session_id,
                    content=command.query,
                )
                await uow.chat_history_repository.add_assistant_message(
                    session_id=command.session_id,
                    content=command.answer,
                    context=command.context,
                    diagrams=command.diagrams,
                )

            # Index assistant answer for cross-session retrieval
            if self.vector_storage and self.embedding_provider and command.project_id:
                try:
                    await self.vector_storage.ensure_collection(
                        "chat_memories", dimension=self._vector_dimension
                    )
                    embed_result = await self.embedding_provider.embed_query(
                        command.answer[:2000]
                    )
                    if embed_result.is_ok():
                        embedding = embed_result.ok_value
                        await self.vector_storage.upsert(
                            collection_name="chat_memories",
                            # Qdrant point IDs must be an unsigned int or a UUID
                            # — a "chat_<hex>" string is rejected (400).
                            node_id=str(uuid.uuid4()),
                            vector=embedding,
                            metadata={
                                "session_id": command.session_id,
                                "role": "assistant",
                                "content": command.answer[:1000],
                                "project_id": command.project_id,
                                "created_at": get_now().isoformat(),
                            },
                        )
                except Exception as e:
                    logger.warning("Failed to index chat message: %s", e)

            if self.memory_client:
                try:
                    async with self.memory_client as mem:
                        # Store the exchange in short-term memory. The previous
                        # keyword "poisoning" pre-filter was removed: it blocked
                        # legitimate requests like "từ giờ nói tiếng Nga" (the
                        # phrase "từ giờ" matched). Persisting the conversation
                        # is benign; defending against prompt-injection belongs
                        # in the extraction prompt, not a storage blocklist.
                        await mem.short_term.add_message(
                            session_id=command.session_id,
                            role="user",
                            content=command.query,
                        )
                        await mem.short_term.add_message(
                            session_id=command.session_id,
                            role="assistant",
                            content=command.answer,
                        )
                except Exception as e:
                    logger.warning("Failed to store in neo4j-agent-memory: %s", e)

            return Return.ok(None)
        except Exception as e:
            logger.error("Failed to save chat messages: %s", e)
            return Return.err(Error(code="save_failed", message=str(e)))
