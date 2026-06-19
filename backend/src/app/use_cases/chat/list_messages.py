from dataclasses import dataclass
from typing import List

from src.app.services.unit_of_work import UnitOfWork
from src.domain.chat_models import ChatMessage
from libs.result import Result, Return, Error


@dataclass
class ListChatMessagesCommand:
    user_id: str
    session_id: str


class ListChatMessagesUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: ListChatMessagesCommand
    ) -> Result[List[ChatMessage], Error]:
        # TODO: Validate user owns the session
        async with self.unit_of_work as uow:
            messages = await uow.chat_history_repository.get_messages_by_session(
                command.session_id
            )
            return Return.ok(messages)
