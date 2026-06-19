from dataclasses import dataclass
from typing import Callable

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import Repo


@dataclass
class GetRepoInternalCommand:
    repo_id: str


@dataclass
class GetRepoInternalResult:
    repo: Repo


class GetRepoInternalUseCase:
    """Internal use case to retrieve a repository by ID without checking user ownership.

    Intended for background agents (like Zed) that operate autonomously and need
    repository metadata (e.g. the local clone path) without a request-scoped user.

    A unit-of-work factory is held rather than a single instance so that every
    ``execute`` call opens a fresh session. This keeps the use case safe to reuse
    across multiple tool invocations and avoids asyncio loop contamination.
    """

    def __init__(self, uow_factory: Callable[[], UnitOfWork]):
        self._uow_factory = uow_factory

    async def execute(
        self, command: GetRepoInternalCommand
    ) -> Result[GetRepoInternalResult, Error]:
        """
        Retrieve a repository by its identifier.

        Args:
            command: Command carrying the target repo_id.

        Returns:
            Result containing GetRepoInternalResult or an Error when not found.
        """
        async with self._uow_factory() as uow:
            repo = await uow.repo_repository.get_by_id(command.repo_id)
            if not repo:
                return Return.err(
                    Error(
                        code="repo_not_found",
                        message="Repository not found",
                        reason=f"Repo {command.repo_id} not found",
                    )
                )
            return Return.ok(GetRepoInternalResult(repo=repo))
