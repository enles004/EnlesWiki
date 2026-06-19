import logging
from dataclasses import dataclass

from libs.result import Result, Error, Return
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class UnlinkGithubAccountCommand:
    user_id: str


@dataclass
class UnlinkGithubAccountResult:
    success: bool


class UnlinkGithubAccountUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: UnlinkGithubAccountCommand
    ) -> Result[UnlinkGithubAccountResult, Error]:
        logger.info(
            f"Received UnlinkGithubAccountCommand for user_id='{command.user_id}'"
        )

        async with self.unit_of_work as uow:
            existing = await uow.user_github_repository.find_by_user_id(command.user_id)

            if existing.is_err() or not existing.ok_value:
                logger.warning(
                    f"No GitHub account linked for user_id='{command.user_id}'"
                )
                return Return.err(
                    Error(
                        code="github_not_linked",
                        message="No GitHub account is linked",
                        reason="User has no linked GitHub account to unlink",
                    )
                )

            github_record = existing.ok_value

            # Delete chat sessions and session graphs before repos
            deleted_session_ids = await uow.chat_history_repository.delete_sessions_by_user(
                command.user_id
            )
            if deleted_session_ids:
                await uow.session_graph_repository.delete_by_session_ids(deleted_session_ids)

            # Delete repos and their ingestion jobs before unlinking
            repos = await uow.repo_repository.list_by_user(github_record.id)
            for repo in repos:
                await uow.ingestion_job_repository.delete_by_repo(repo.id)
            await uow.repo_repository.delete_all_by_user(github_record.id)

            await uow.github_repo_repository.delete_by_user_github_id(github_record.id)

            await uow.user_github_repository.delete(github_record)

            logger.info(
                f"Successfully unlinked GitHub account for user_id='{command.user_id}'"
            )
            return Return.ok(UnlinkGithubAccountResult(success=True))
