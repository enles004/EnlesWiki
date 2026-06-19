import logging
from dataclasses import dataclass

from sqlalchemy import select, func, desc
from src.domain.sql_models import IngestionJob, Repo

from libs.result import Error, Result, Return
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class ListJobsCommand:
    status: str | None = None
    repo_id: str | None = None
    page: int = 1
    page_size: int = 20


@dataclass
class ListJobsResult:
    jobs: list[dict]
    total: int


class ListAdminJobsUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ListJobsCommand) -> Result[ListJobsResult, Error]:
        try:
            async with self.unit_of_work as uow:
                stmt = select(
                    IngestionJob,
                    Repo.name.label("repo_name")
                ).outerjoin(Repo, Repo.id == IngestionJob.repo_id)

                count_stmt = select(func.count(IngestionJob.id))

                if command.status:
                    stmt = stmt.where(IngestionJob.status == command.status)
                    count_stmt = count_stmt.where(IngestionJob.status == command.status)
                if command.repo_id:
                    stmt = stmt.where(IngestionJob.repo_id == command.repo_id)
                    count_stmt = count_stmt.where(IngestionJob.repo_id == command.repo_id)

                stmt = stmt.order_by(desc(IngestionJob.created_at))
                stmt = stmt.limit(command.page_size).offset((command.page - 1) * command.page_size)

                result = await uow.session.execute(stmt)
                rows = result.all()

                jobs = []
                for row in rows:
                    job_obj = row[0]
                    repo_name = row[1]
                    job_dict = {c.name: getattr(job_obj, c.name) for c in job_obj.__table__.columns}
                    job_dict["repo_name"] = repo_name
                    jobs.append(job_dict)

                count_result = await uow.session.execute(count_stmt)
                total = count_result.scalar() or 0
                return Return.ok(ListJobsResult(jobs=jobs, total=total))
        except Exception as e:
            logger.error(f"Failed to list jobs: {e}", exc_info=True)
            return Return.err(Error(code="list_jobs_failed", message=str(e)))
