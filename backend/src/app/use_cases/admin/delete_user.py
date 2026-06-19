from dataclasses import dataclass
from typing import Any

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork


@dataclass
class DeleteUserCommand:
    user_id: str


class DeleteUserUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: DeleteUserCommand) -> Result[None, Error]:
        async with self.unit_of_work as uow:
            result = await uow.user_repository.find_by_id(command.user_id)
            if result.is_err():
                return result

            user = result.ok_value
            if not user:
                return Return.err(
                    Error(
                        code="user_not_found",
                        message="User not found",
                        reason=f"User with id '{command.user_id}' was not found",
                    )
                )

            await uow.user_repository.delete(user)
            await uow.commit()

            return Return.ok(None)
