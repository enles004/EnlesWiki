from abc import ABC, abstractmethod
from typing import Optional

from src.domain.feedback_models import CorrectionRecord


class CorrectionRepository(ABC):
    @abstractmethod
    async def add(self, record: CorrectionRecord) -> None:
        pass

    @abstractmethod
    async def get(self, record_id: str) -> Optional[CorrectionRecord]:
        pass

    @abstractmethod
    async def update(self, record: CorrectionRecord) -> None:
        pass

    @abstractmethod
    async def get_verified_corrections(
        self, limit: int = 100
    ) -> list[CorrectionRecord]:
        pass

    @abstractmethod
    async def search_similar(
        self,
        query_embedding: list[float],
        top_k: int = 3,
        min_confidence: float = 0.5,
        min_similarity: float = 0.8,
    ) -> list[CorrectionRecord]:
        pass

    @abstractmethod
    async def increment_usage(self, record_id: str) -> None:
        pass
