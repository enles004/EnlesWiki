from abc import ABC, abstractmethod

from libs.result import Result, Error
from src.domain.models import SearchResult


class Retriever(ABC):
    @abstractmethod
    async def retrieve(
        self, query: str, top_k: int, project_id: str | None
    ) -> Result[list[SearchResult], Error]:
        pass
