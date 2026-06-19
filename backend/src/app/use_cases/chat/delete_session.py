from dataclasses import dataclass

from src.app.services.unit_of_work import UnitOfWork
from libs.result import Result, Return, Error


@dataclass
class DeleteChatSessionCommand:
    user_id: str
    session_id: str


class DeleteChatSessionUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: DeleteChatSessionCommand) -> Result[None, Error]:
        # TODO: Validate user owns the session before deleting
        async with self.unit_of_work as uow:
            await uow.chat_history_repository.delete_session(command.session_id)
        return Return.ok(None)
