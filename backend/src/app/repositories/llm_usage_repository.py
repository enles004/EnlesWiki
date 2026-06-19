from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.sql_models import LLMUsageLog


class LLMUsageRepository(ABC):
    @abstractmethod
    async def add(self, log: LLMUsageLog) -> None:
        pass

    @abstractmethod
    async def find_by_id(self, log_id: str) -> LLMUsageLog | None:
        pass

    @abstractmethod
    async def find_all(
        self,
        page: int = 1,
        page_size: int = 20,
        purpose: str | None = None,
        user_id: str | None = None,
        repo_id: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> tuple[list[LLMUsageLog], int]:
        pass

    @abstractmethod
    async def get_total_stats(
        self,
        from_date: str | None = None,
        to_date: str | None = None,
        repo_id: str | None = None,
    ) -> dict:
        pass

    @abstractmethod
    async def get_by_purpose(
        self, purpose: str, from_date: str | None = None, to_date: str | None = None
    ) -> list[LLMUsageLog]:
        pass

    @abstractmethod
    async def get_breakdown(
        self, group_by: list[str], since: datetime, limit: int = 20
    ) -> list[dict]:
        """
        Aggregate usage grouped by the given dimensions.

        Args:
            group_by: Dimensions, subset of {"user", "repo", "purpose", "model"}
            since: Only include logs created at/after this time
            limit: Max rows returned (sorted by cost desc)

        Returns:
            List of dicts with the group keys (+ user_id/repo_id when
            grouping by user/repo) and calls / total_tokens / estimated_cost
        """
        pass

    @abstractmethod
    async def get_daily_series(self, since: datetime) -> list[dict]:
        """
        Per-day usage totals since the given time.

        Returns:
            List of {"date": "YYYY-MM-DD", "cost": float, "calls": int, "tokens": int}
        """
        pass
