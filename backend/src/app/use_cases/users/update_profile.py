import logging
from dataclasses import dataclass

from libs.result import Result, Error, Return
from libs.datetime import get_now

logger = logging.getLogger(__name__)


@dataclass
class UpdateUserProfileCommand:
    user_id: str
    username: str


class UpdateUserProfileUseCase:
    def __init__(self, unit_of_work):
        self.unit_of_work = unit_of_work

    async def execute(self, command: UpdateUserProfileCommand) -> Result[None, Error]:
        async with self.unit_of_work as uow:
            user_result = await uow.user_repository.find_by_id(command.user_id)
            if user_result.is_err() or not user_result.ok_value:
                return Return.err(Error(
                    code="user_not_found",
                    message="User not found",
                ))

            user = user_result.ok_value
            user.username = command.username
            user.updated_at = get_now()
            await uow.user_repository.update(user)

        return Return.ok(None)
