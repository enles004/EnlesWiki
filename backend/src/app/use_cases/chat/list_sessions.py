from dataclasses import dataclass
from typing import List

from src.app.services.unit_of_work import UnitOfWork
from src.domain.chat_models import ChatSession
from libs.result import Result, Return, Error


@dataclass
class ListChatSessionsCommand:
    user_id: str
    repo_id: str
    page: int = 1
    per_page: int = 20


class ListChatSessionsUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: ListChatSessionsCommand
    ) -> Result[List[ChatSession], Error]:
        async with self.unit_of_work as uow:
            sessions = await uow.chat_history_repository.list_sessions_by_repo(
                command.user_id, command.repo_id, command.page, command.per_page
            )
            return Return.ok(sessions)
