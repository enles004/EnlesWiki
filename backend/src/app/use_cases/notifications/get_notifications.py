import logging
from dataclasses import dataclass

from libs.result import Result, Error, Return

logger = logging.getLogger(__name__)


@dataclass
class GetNotificationsCommand:
    user_id: str
    page: int = 1
    page_size: int = 20
    unread_only: bool = False


@dataclass
class NotificationItem:
    id: str
    title: str
    body: str
    type: str
    is_read: bool
    created_at: str


@dataclass
class GetNotificationsResult:
    items: list[NotificationItem]
    total: int
    unread_count: int


class GetNotificationsUseCase:
    def __init__(self, unit_of_work):
        self.unit_of_work = unit_of_work

    async def execute(self, command: GetNotificationsCommand) -> Result[GetNotificationsResult, Error]:
        async with self.unit_of_work as uow:
            items, total = await uow.notification_repository.find_by_user(
                user_id=command.user_id,
                page=command.page,
                page_size=command.page_size,
                unread_only=command.unread_only,
            )

            unread_items, _ = await uow.notification_repository.find_by_user(
                user_id=command.user_id,
                unread_only=True,
            )

            return Return.ok(GetNotificationsResult(
                items=[
                    NotificationItem(
                        id=n.id,
                        title=n.title,
                        body=n.body,
                        type=n.type,
                        is_read=n.is_read,
                        created_at=n.created_at.isoformat(),
                    )
                    for n in items
                ],
                total=total,
                unread_count=len(unread_items),
            ))
