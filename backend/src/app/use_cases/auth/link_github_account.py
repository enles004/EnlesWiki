import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from libs.datetime import get_now
from libs.result import Result, Error, Return, is_err
from src.adapters.services.github_service import GitHubService
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import UserGithub

logger = logging.getLogger(__name__)


@dataclass
class LinkGithubAccountCommand:
    user_id: str
    github_token: str


@dataclass
class LinkGithubAccountResult:
    user_github: UserGithub


class LinkGithubAccountUseCase:
    def __init__(self, unit_of_work: UnitOfWork, github_service: GitHubService):
        self.unit_of_work = unit_of_work
        self.github_service = github_service

    async def execute(
        self, command: LinkGithubAccountCommand
    ) -> Result[LinkGithubAccountResult, Error]:
        logger.info(
            f"Received LinkGithubAccountCommand for user_id='{command.user_id}'"
        )

        github_user_info = await self.github_service.verify_token_and_get_user(
            command.github_token
        )

        if github_user_info.is_err():
            logger.warning(
                f"Failed to verify GitHub token for user_id='{command.user_id}'"
            )
            error = github_user_info.err_value
            return Return.err(
                Error(
                    code=error.code,
                    message=error.message,
                    reason=error.reason,
                )
            )

        async with self.unit_of_work as uow:
            github_user_info = github_user_info.ok_value
            user = await uow.user_repository.find_by_id(command.user_id)
            if not user:
                logger.warning(f"User not found for user_id='{command.user_id}'")
                return Return.err(
                    Error(
                        code="user_not_found",
                        message="User not found",
                        reason=f"User with id {command.user_id} does not exist",
                    )
                )

            existing_user_github = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )

            existing_by_username = (
                await uow.user_github_repository.find_by_github_username(
                    github_user_info.username
                )
            )

            existing_by_username = existing_by_username.ok_value
            if existing_by_username and existing_by_username.user_id != command.user_id:
                logger.warning(
                    f"GitHub account already linked to another user: username='{github_user_info.username}'"
                )
                return Return.err(
                    Error(
                        code="github_account_already_linked",
                        message="This GitHub account is already linked to another user",
                        reason="GitHub username already exists",
                    )
                )

            if existing_user_github := existing_user_github.ok_value:
                existing_user_github.github_token = command.github_token
                existing_user_github.github_username = github_user_info.username
                existing_user_github.github_email = github_user_info.email
                existing_user_github.updated_at = get_now()

                await uow.user_github_repository.update(existing_user_github)
                logger.info(
                    f"Updated GitHub link for user_id='{command.user_id}', github_username='{github_user_info.username}'"
                )
                return Return.ok(
                    LinkGithubAccountResult(user_github=existing_user_github)
                )

            user_github = UserGithub(
                user_id=command.user_id,
                github_username=github_user_info.username,
                github_email=github_user_info.email,
                github_token=command.github_token,
            )

            await uow.user_github_repository.add(user_github)
            logger.info(
                f"Created GitHub link for user_id='{command.user_id}', github_username='{github_user_info.username}'"
            )
            return Return.ok(LinkGithubAccountResult(user_github=user_github))
