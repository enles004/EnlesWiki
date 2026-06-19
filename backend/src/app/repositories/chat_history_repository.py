from abc import ABC, abstractmethod
from typing import List, Optional
from src.domain.chat_models import ChatSession, ChatMessage


class ChatHistoryRepository(ABC):
    @abstractmethod
    async def create_session(self, session: ChatSession) -> None:
        pass

    @abstractmethod
    async def get_session(self, session_id: str) -> Optional[ChatSession]:
        pass

    @abstractmethod
    async def list_sessions_by_repo(
        self, user_id: str, repo_id: str
    ) -> List[ChatSession]:
        pass

    @abstractmethod
    async def add_message(self, message: ChatMessage) -> None:
        pass

    @abstractmethod
    async def get_messages_by_session(self, session_id: str) -> List[ChatMessage]:
        pass

    @abstractmethod
    async def delete_session(self, session_id: str) -> None:
        pass

    @abstractmethod
    async def delete_sessions_by_user(self, user_id: str) -> list[str]:
        """Delete all chat sessions and messages for a user. Returns deleted session IDs."""
        pass

    @abstractmethod
    async def update_session(self, session: ChatSession) -> None:
        pass
