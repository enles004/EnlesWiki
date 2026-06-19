import logging
from dataclasses import dataclass

from libs.result import Result, Error, Return
from libs.datetime import get_now

logger = logging.getLogger(__name__)


@dataclass
class ChangePasswordCommand:
    user_id: str
    current_password: str
    new_password: str


class ChangePasswordUseCase:
    def __init__(self, unit_of_work, auth_service):
        self.unit_of_work = unit_of_work
        self.auth_service = auth_service

    async def execute(self, command: ChangePasswordCommand) -> Result[None, Error]:
        async with self.unit_of_work as uow:
            user_result = await uow.user_repository.find_by_id(command.user_id)
            if user_result.is_err() or not user_result.ok_value:
                return Return.err(Error(
                    code="user_not_found",
                    message="User not found",
                ))

            user = user_result.ok_value

            is_valid = await self.auth_service.verify_password(
                command.current_password, user.hashed_password
            )
            if not is_valid:
                return Return.err(Error(
                    code="invalid_current_password",
                    message="Current password is incorrect",
                ))

            new_hash = await self.auth_service.hash_password(command.new_password)
            user.hashed_password = new_hash
            user.updated_at = get_now()
            await uow.user_repository.update(user)

        return Return.ok(None)
