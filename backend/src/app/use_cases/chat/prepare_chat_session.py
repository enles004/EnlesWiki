import logging
from dataclasses import dataclass
from typing import Optional

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.domain.models import RepoStatus

logger = logging.getLogger(__name__)


@dataclass
class PrepareChatSessionCommand:
    """Command to validate repository access and prepare a chat session."""

    user_id: str
    project_id: str
    query: str
    session_id: Optional[str] = None


@dataclass
class PrepareChatSessionResult:
    """Result containing the prepared session identifiers."""

    session_id: str
    session_title: str


class PrepareChatSessionUseCase:
    """
    Validates user access to a repository and sets up the chat session.

    Responsibilities:
        - Confirm user's GitHub account is linked
        - Confirm the user owns the requested repository
        - Confirm the repository is in the indexed state
        - Get or create a chat session for the conversation
        - Auto-title new sessions from the opening query
    """

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: PrepareChatSessionCommand
    ) -> Result[PrepareChatSessionResult, Error]:
        """
        Validate access and return a ready chat session.

        Args:
            command: PrepareChatSessionCommand with user, project, and query.

        Returns:
            Result containing session_id and session_title, or Error.
        """
        async with self.unit_of_work as uow:
            ug_result = await uow.user_github_repository.find_by_user_id(command.user_id)
            if ug_result.is_err() or not ug_result.ok_value:
                return Return.err(
                    Error(
                        code="user_github_not_found",
                        message="User GitHub account not found",
                    )
                )

            repo = await uow.repo_repository.get_by_id(
                command.project_id, ug_result.ok_value.id
            )
            if not repo:
                return Return.err(
                    Error(code="repo_not_found", message="Repository not found")
                )

            if repo.status != RepoStatus.indexed:
                return Return.err(
                    Error(code="repo_not_indexed", message="Repository not indexed")
                )

            session = await uow.chat_history_repository.get_or_create_session(
                user_id=command.user_id,
                repo_id=command.project_id,
                session_id=command.session_id,
            )

            if session.title == "New Chat":
                new_title = command.query[:50] + (
                    "..." if len(command.query) > 50 else ""
                )
                await uow.chat_history_repository.update_session_title(
                    session.id, new_title
                )
                session.title = new_title

            return Return.ok(
                PrepareChatSessionResult(
                    session_id=session.id,
                    session_title=session.title,
                )
            )
