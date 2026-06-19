from dataclasses import dataclass
from typing import List

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import IngestionJob


@dataclass
class GetRepoLogsCommand:
    user_id: str
    repo_id: str


@dataclass
class GetRepoLogsResult:
    logs: List[IngestionJob]


class GetRepoLogsUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: GetRepoLogsCommand) -> Result:
        async with self.unit_of_work as uow:
            repo = await uow.repo_repository.get_by_id(command.repo_id, command.user_id)
            if not repo:
                return Return.err(
                    Error(
                        code="repo_not_found",
                        message="Repository not found",
                        reason=f"Repo {command.repo_id} not found",
                    )
                )
            logs = await uow.ingestion_job_repository.list_by_repo(repo.id)
        return Return.ok(GetRepoLogsResult(logs=logs))
