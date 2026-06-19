from dataclasses import dataclass

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import Repo


@dataclass
class GetRepoCommand:
    user_id: str
    repo_id: str


@dataclass
class GetRepoResult:
    repo: Repo


class GetRepoUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: GetRepoCommand) -> Result[GetRepoResult, Error]:
        async with self.unit_of_work as uow:
            user_github_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )

            if user_github_result.is_err():
                return Return.err(user_github_result.err_value)

            user_github = user_github_result.ok_value
            if not user_github:
                return Return.err(
                    Error(
                        code="user_github_not_linked",
                        message="User has not linked GitHub account",
                    )
                )

            repo = await uow.repo_repository.get_by_id(command.repo_id, user_github.id)
            if not repo:
                return Return.err(
                    Error(
                        code="repo_not_found",
                        message="Repository not found",
                        reason=f"Repo {command.repo_id} not found",
                    )
                )
            return Return.ok(GetRepoResult(repo=repo))
