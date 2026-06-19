from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.sql_models import SystemEvent


class SystemEventRepository(ABC):
    @abstractmethod
    async def add(self, event: SystemEvent) -> None:
        pass

    @abstractmethod
    async def find_by_id(self, event_id: str) -> SystemEvent | None:
        pass

    @abstractmethod
    async def find_all(
        self,
        page: int = 1,
        page_size: int = 20,
        event_type: str | None = None,
        severity: str | None = None,
        unresolved_only: bool = False,
    ) -> tuple[list[SystemEvent], int]:
        pass

    @abstractmethod
    async def get_recent_unresolved(self, limit: int = 10) -> list[SystemEvent]:
        pass

    @abstractmethod
    async def mark_resolved(self, event_id: str, resolved_by: str) -> SystemEvent | None:
        pass

    @abstractmethod
    async def count_by_day(self, since: datetime) -> list[dict]:
        """
        Per-day count of system events since the given time.

        Returns:
            List of {"date": "YYYY-MM-DD", "count": int}
        """
        pass
