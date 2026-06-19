from dataclasses import dataclass
from typing import Optional

from libs.result import Result, Return, Error, Err
from src.app.services.unit_of_work import UnitOfWork
from src.domain import Repo
from src.domain.models import RepoStatus


@dataclass
class AddRepoFromGitHubCommand:
    user_id: str
    name: str
    git_url: str
    default_branch: str


class AddRepoFromGitHubUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.uow = unit_of_work

    async def execute(self, command: AddRepoFromGitHubCommand) -> Result[Repo, Error]:
        async with self.uow as uow:
            # 1. Get User GitHub (needed because Repo.user_id refers to user_github.id)
            user_github_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )

            if user_github_result.is_err():
                return Err(user_github_result.err_value)

            user_github = user_github_result.ok_value
            if not user_github:
                return Err(
                    Error(
                        code="user_github_not_found",
                        message="User has not linked GitHub account",
                    )
                )

            # Check if repo already exists for user by name or git_url?
            # Implied uniqueness constraints might be handled by DB,
            # but usually we check git_url uniqueness per user or globally depending on domain.

            # Simple implementation: Create directly
            new_repo = Repo(
                user_id=user_github.id,
                name=command.name,
                git_url=command.git_url,
                default_branch=command.default_branch,
                status=RepoStatus.not_indexed,
            )

            await uow.repo_repository.add(new_repo)
            await uow.commit()

            return Return.ok(new_repo)
