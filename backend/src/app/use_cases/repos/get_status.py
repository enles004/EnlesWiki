from dataclasses import dataclass

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork


@dataclass
class GetRepoStatusCommand:
    user_id: str
    repo_id: str


@dataclass
class GetRepoStatusResult:
    status: str
    error_log: str | None


class GetRepoStatusUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: GetRepoStatusCommand) -> Result:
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
        return Return.ok(
            GetRepoStatusResult(status=repo.status, error_log=repo.error_log)
        )
