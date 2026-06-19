from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.domain.models import SearchResult


@dataclass
class RankedResult:
    result: SearchResult
    original_score: float
    rerank_score: float
    final_score: float


class ReRanker(ABC):
    @abstractmethod
    async def rerank(
        self,
        query: str,
        candidates: list[SearchResult],
        top_k: int = 5,
    ) -> list[SearchResult]:
        pass
