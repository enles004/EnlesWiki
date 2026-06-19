from abc import ABC, abstractmethod

from src.domain.notification import Notification


class NotificationRepository(ABC):
    @abstractmethod
    async def find_by_id(self, notification_id: str) -> Notification | None:
        pass

    @abstractmethod
    async def find_by_user(
        self, user_id: str, page: int = 1, page_size: int = 20, unread_only: bool = False
    ) -> tuple[list[Notification], int]:
        pass

    @abstractmethod
    async def find_broadcast(self, page: int = 1, page_size: int = 20) -> tuple[list[Notification], int]:
        pass

    @abstractmethod
    async def find_all(self, page: int = 1, page_size: int = 20) -> tuple[list[Notification], int]:
        pass

    @abstractmethod
    async def find_unread_for_user(self, user_id: str, since_id: str | None = None) -> list[Notification]:
        """Get unread notifications for a user (user-specific + broadcast) created after since_id.
        If since_id is None or the referenced notification doesn't exist, returns all unread.
        """
        pass

    @abstractmethod
    async def create(self, notification: Notification) -> None:
        pass

    @abstractmethod
    async def mark_read(self, notification_id: str, user_id: str) -> Notification | None:
        pass
