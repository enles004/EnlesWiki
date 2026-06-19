from abc import ABC, abstractmethod

from datetime import datetime

from src.domain.sql_models import IngestionJob


class IngestionJobRepository(ABC):
    @abstractmethod
    async def add(self, job: IngestionJob) -> None:
        pass

    @abstractmethod
    async def get_by_id(self, job_id: str) -> IngestionJob | None:
        pass

    @abstractmethod
    async def latest_for_repo(
        self, repo_id: str, job_type: str | None = None
    ) -> IngestionJob | None:
        pass

    @abstractmethod
    async def list_by_repo(self, repo_id: str) -> list[IngestionJob]:
        pass

    @abstractmethod
    async def delete_by_repo(self, repo_id: str) -> None:
        pass

    @abstractmethod
    async def update_status(
        self,
        job_id: str,
        status: str,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
        error_log: str | None = None,
    ) -> IngestionJob | None:
        pass

    @abstractmethod
    async def count_by_day(self, since: datetime) -> list[dict]:
        """
        Per-day counts of completed/failed ingestion jobs since the given time.

        Returns:
            List of {"date": "YYYY-MM-DD", "completed": int, "failed": int}
        """
        pass
