import logging
from dataclasses import dataclass

from libs.result import Result, Error, Return

logger = logging.getLogger(__name__)


@dataclass
class MarkNotificationReadCommand:
    notification_id: str
    user_id: str


class MarkNotificationReadUseCase:
    def __init__(self, unit_of_work):
        self.unit_of_work = unit_of_work

    async def execute(self, command: MarkNotificationReadCommand) -> Result[None, Error]:
        async with self.unit_of_work as uow:
            notif = await uow.notification_repository.mark_read(
                command.notification_id, command.user_id
            )
            if not notif:
                return Return.err(Error(
                    code="notification_not_found",
                    message="Notification not found",
                ))
            return Return.ok(None)
