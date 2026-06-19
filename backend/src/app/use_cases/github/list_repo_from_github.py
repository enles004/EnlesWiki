import logging
from dataclasses import dataclass
from typing import List

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.app.services.github import GitHub

logger = logging.getLogger(__name__)


@dataclass
class ListReposFromGitHubCommand:
    user_id: str
    sync: bool = False


@dataclass
class ListReposFromGitHubResult:
    repos: List[dict]
    synced_at: str | None


class ListReposFromGitHubUseCase:
    def __init__(self, unit_of_work: UnitOfWork, github_service: GitHub):
        self.unit_of_work = unit_of_work
        self.github_service = github_service

    async def execute(
        self, command: ListReposFromGitHubCommand
    ) -> Result[ListReposFromGitHubResult, Error]:
        logger.info(
            f"Received ListReposFromGitHubCommand for user_id='{command.user_id}'"
        )

        async with self.unit_of_work as uow:
            user_github_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )

            if user_github_result.is_err():
                error = user_github_result.err_value
                logger.error(
                    f"Failed to find GitHub account for user_id='{command.user_id}': {error.message}"
                )
                return Return.err(error)

            user_github = user_github_result.ok_value
            if not user_github:
                logger.warning(
                    f"GitHub account not linked for user_id='{command.user_id}'"
                )
                return Return.err(
                    Error(
                        code="github_not_linked",
                        message="GitHub account not linked",
                        reason="User has not linked their GitHub account",
                    )
                )

            repos_result = await uow.github_repo_repository.find_by_user_github_id(
                user_github.id
            )

            if repos_result.is_err():
                error = repos_result.err_value
                logger.error(
                    f"Failed to fetch cached repos for user_id='{command.user_id}': {error.message}"
                )
                return Return.err(error)

            repos = repos_result.ok_value

            # Fetch from GitHub if explicitly requested OR if cache is empty
            if command.sync or not repos:
                logger.info(
                    f"Syncing repos from GitHub for user_id='{command.user_id}'"
                )
                gh_repos_result = await self.github_service.get_all_repositories(
                    user_github.github_token
                )

                if gh_repos_result.is_err():
                    # If we have cached repos, we can still return them even if sync fails
                    if repos:
                        logger.warning(
                            f"Failed to sync with GitHub, returning cached repos: {gh_repos_result.err_value.message}"
                        )
                    else:
                        return Return.err(gh_repos_result.err_value)
                else:
                    gh_repos = gh_repos_result.ok_value
                    # Upsert to DB
                    upsert_result = await uow.github_repo_repository.upsert_repos(
                        user_github.id, gh_repos
                    )
                    if upsert_result.is_err():
                        logger.error(
                            f"Failed to upsert GitHub repos: {upsert_result.err_value.message}"
                        )

                    # Update synced_at
                    user_github.repos_synced_at = (
                        uow.session.bind_get_now()
                        if hasattr(uow.session, "bind_get_now")
                        else None
                    )
                    # Fallback to local get_now if uow doesn't provide it
                    if not user_github.repos_synced_at:
                        from libs.datetime import get_now

                        user_github.repos_synced_at = get_now()

                    await uow.user_github_repository.update(user_github)

                    # Refetch to get model objects
                    repos_result = (
                        await uow.github_repo_repository.find_by_user_github_id(
                            user_github.id
                        )
                    )
                    repos = repos_result.ok_value

            synced_at = (
                user_github.repos_synced_at.isoformat()
                if user_github.repos_synced_at
                else None
            )

            logger.info(
                f"Returning {len(repos)} repositories for user_id='{command.user_id}'"
            )

            repos_data = [
                {
                    "id": repo.github_repo_id,
                    "name": repo.name,
                    "full_name": repo.full_name,
                    "description": repo.description,
                    "html_url": repo.html_url,
                    "clone_url": repo.clone_url,
                    "default_branch": repo.default_branch,
                    "private": repo.private,
                    "language": repo.language,
                    "stargazers_count": repo.stargazers_count,
                }
                for repo in repos
            ]

            return Return.ok(
                ListReposFromGitHubResult(repos=repos_data, synced_at=synced_at)
            )
