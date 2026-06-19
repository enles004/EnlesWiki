from abc import ABC, abstractmethod
from typing import Any, Dict

from src.domain.chat_models import ChatMessage


class MemoryService(ABC):
    @abstractmethod
    async def get_short_term_memory(
        self, session_id: str, k: int = 5
    ) -> list[ChatMessage]:
        """Get the k most recent messages for a session."""
        pass

    @abstractmethod
    async def get_memory_context(
        self,
        session_id: str,
        query: str | None = None,
        project_id: str | None = None,
    ) -> Dict[str, Any]:
        """Get memory context including history and summary."""
        pass

    @abstractmethod
    async def update_summary(self, session_id: str) -> None:
        """Update the session summary using LLM (async fire-and-forget)."""
        pass
