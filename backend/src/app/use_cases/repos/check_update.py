import logging
from dataclasses import dataclass

from libs.result import Result, Return, Error, Err
from src.app.services.github import GitHub
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class CheckRepoUpdateCommand:
    user_id: str
    repo_id: str


@dataclass
class CheckRepoUpdateResult:
    repo_id: str
    current_hash: str | None
    latest_hash: str
    update_available: bool


class CheckRepoUpdateUseCase:
    def __init__(self, unit_of_work: UnitOfWork, github_service: GitHub):
        self.unit_of_work = unit_of_work
        self.github_service = github_service

    async def execute(
        self, command: CheckRepoUpdateCommand
    ) -> Result[CheckRepoUpdateResult, Error]:
        async with self.unit_of_work as uow:
            # 1. Get User GitHub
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

            # 2. Get Repo
            repo = await uow.repo_repository.get_by_id(
                repo_id=command.repo_id,
                user_id=user_github.id,
            )
            if not repo:
                return Err(
                    Error(
                        code="repo_not_found",
                        message="Repository not found",
                    )
                )

            # 3. Get latest hash from GitHub
            # Extract owner/repo from URL or name
            repo_full_name = repo.name
            if repo.git_url and "github.com" in repo.git_url:
                try:
                    parts = (
                        repo.git_url.split("github.com")[-1]
                        .lstrip("/:")
                        .split(".git")[0]
                    )
                    if "/" in parts:
                        repo_full_name = parts
                except Exception:
                    pass

            hash_result = await self.github_service.get_latest_remote_hash(
                token=user_github.github_token,
                repo_full_name=repo_full_name,
                branch=repo.default_branch,
            )

            if hash_result.is_err():
                return Err(hash_result.err_value)

            latest_hash = hash_result.ok_value
            update_available = (
                repo.last_commit_hash is not None and repo.last_commit_hash != latest_hash
            )

            return Return.ok(
                CheckRepoUpdateResult(
                    repo_id=repo.id,
                    current_hash=repo.last_commit_hash,
                    latest_hash=latest_hash,
                    update_available=update_available,
                )
            )
