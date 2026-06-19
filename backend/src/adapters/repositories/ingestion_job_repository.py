from datetime import datetime

from sqlalchemy import case, delete, func, select
from sqlalchemy.ext.asyncio.session import AsyncSession

from src.domain.sql_models import IngestionJob
from src.app.repositories.ingestion_job_repository import (
    IngestionJobRepository as IngestionJobRepositoryInterface,
)


class IngestionJobRepository(IngestionJobRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, job: IngestionJob):
        self.session.add(job)

    async def get_by_id(self, job_id: str) -> IngestionJob | None:
        result = await self.session.execute(
            select(IngestionJob).where(IngestionJob.id == job_id)
        )
        return result.scalars().first()

    async def latest_for_repo(self, repo_id: str, job_type: str | None = None):
        query = select(IngestionJob).where(IngestionJob.repo_id == repo_id)
        if job_type:
            query = query.where(IngestionJob.job_type == job_type)
        query = query.order_by(IngestionJob.created_at.desc())
        result = await self.session.execute(query)
        return result.scalars().first()

    async def list_by_repo(self, repo_id: str) -> list[IngestionJob]:
        result = await self.session.execute(
            select(IngestionJob)
            .where(IngestionJob.repo_id == repo_id)
            .order_by(IngestionJob.created_at.desc())
        )
        return list(result.scalars().all())

    async def delete_by_repo(self, repo_id: str):
        await self.session.execute(
            delete(IngestionJob).where(IngestionJob.repo_id == repo_id)
        )

    async def update_status(
        self,
        job_id: str,
        status: str,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
        error_log: str | None = None,
    ) -> IngestionJob | None:
        job = await self.get_by_id(job_id)
        if not job:
            return None
        job.status = status
        job.started_at = started_at or job.started_at
        job.completed_at = completed_at or job.completed_at
        job.error_log = error_log
        job.updated_at = datetime.now()
        self.session.add(job)
        return job

    async def count_by_day(self, since: datetime) -> list[dict]:
        """Per-day completed/failed job counts for the timeline chart."""
        ts = func.coalesce(IngestionJob.completed_at, IngestionJob.started_at)
        day = func.date(ts).label("date")
        result = await self.session.execute(
            select(
                day,
                func.sum(case((IngestionJob.status == "completed", 1), else_=0)).label("completed"),
                func.sum(case((IngestionJob.status == "failed", 1), else_=0)).label("failed"),
            )
            .where(ts.isnot(None))
            .where(ts >= since)
            .where(IngestionJob.status.in_(["completed", "failed"]))
            .group_by(day)
            .order_by(day)
        )
        return [
            {"date": str(r.date), "completed": int(r.completed or 0), "failed": int(r.failed or 0)}
            for r in result.all()
        ]
