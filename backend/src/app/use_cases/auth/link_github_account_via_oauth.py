import logging
from dataclasses import dataclass

from libs.result import Result, Error, Return
from src.app.services.github import GitHub
from src.app.services.unit_of_work import UnitOfWork
from src.app.use_cases.auth.link_github_account import (
    LinkGithubAccountUseCase,
    LinkGithubAccountCommand,
    LinkGithubAccountResult,
)

logger = logging.getLogger(__name__)


@dataclass
class LinkGithubAccountViaOAuthCommand:
    """Command to link a GitHub account using an OAuth authorization code."""

    user_id: str
    code: str


class LinkGithubAccountViaOAuthUseCase:
    """
    Use case for linking a GitHub account via the OAuth flow.

    Exchanges the OAuth authorization code for an access token,
    then delegates to LinkGithubAccountUseCase to link the account.
    """

    def __init__(self, unit_of_work: UnitOfWork, github_service: GitHub):
        self.github_service = github_service
        self.link_use_case = LinkGithubAccountUseCase(unit_of_work, github_service)

    async def execute(
        self, command: LinkGithubAccountViaOAuthCommand
    ) -> Result[LinkGithubAccountResult, Error]:
        """
        Execute the OAuth link use case.

        Args:
            command: LinkGithubAccountViaOAuthCommand containing user_id and OAuth code

        Returns:
            Result containing LinkGithubAccountResult or Error
        """
        logger.info(
            f"Received LinkGithubAccountViaOAuthCommand for user_id='{command.user_id}'"
        )

        token_result = await self.github_service.exchange_oauth_code(command.code)
        if token_result.is_err():
            return Return.err(token_result.err_value)

        return await self.link_use_case.execute(
            LinkGithubAccountCommand(
                user_id=command.user_id,
                github_token=token_result.ok_value,
            )
        )
