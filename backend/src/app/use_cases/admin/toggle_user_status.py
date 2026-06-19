from dataclasses import dataclass
from typing import Any

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork


@dataclass
class ToggleUserStatusCommand:
    user_id: str
    active: bool


@dataclass
class ToggleUserStatusResult:
    id: str
    username: str
    email: str
    active: bool
    role: str
    created_at: str
    updated_at: str


class ToggleUserStatusUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: ToggleUserStatusCommand
    ) -> Result[ToggleUserStatusResult, Error]:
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

            # Update status
            user.active = command.active

            await uow.user_repository.update(user)
            await uow.commit()

            return Return.ok(
                ToggleUserStatusResult(
                    id=user.id,
                    username=user.username,
                    email=user.email,
                    active=user.active,
                    role=user.role,
                    created_at=str(user.created_at),
                    updated_at=str(user.updated_at),
                )
            )
