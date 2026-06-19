import logging
from dataclasses import dataclass
from typing import List

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import Repo

logger = logging.getLogger(__name__)


@dataclass
class ListReposCommand:
    user_id: str


@dataclass
class ListReposResult:
    repos: List[Repo]


class ListReposUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: ListReposCommand
    ) -> Result[ListReposResult, Error]:
        async with self.unit_of_work as uow:
            # Step 1: Find UserGithub record for the user
            user_github_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )
            if user_github_result.is_err():
                return Return.ok(ListReposResult(repos=[]))

            user_github = user_github_result.ok_value
            if not user_github:
                return Return.ok(ListReposResult(repos=[]))

            repos = await uow.repo_repository.list_by_user(user_github.id)
            return Return.ok(ListReposResult(repos=repos))
