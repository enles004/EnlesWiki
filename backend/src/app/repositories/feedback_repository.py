from abc import ABC, abstractmethod
from typing import Optional

from src.domain.feedback_models import FeedbackRecord


class FeedbackRepository(ABC):
    @abstractmethod
    async def add(self, record: FeedbackRecord) -> None:
        pass

    @abstractmethod
    async def get(self, record_id: str) -> Optional[FeedbackRecord]:
        pass

    @abstractmethod
    async def get_by_message_id(self, message_id: str) -> Optional[FeedbackRecord]:
        pass

    @abstractmethod
    async def update(self, record: FeedbackRecord) -> None:
        pass

    @abstractmethod
    async def get_pending_corrections(self, limit: int = 50) -> list[FeedbackRecord]:
        pass
