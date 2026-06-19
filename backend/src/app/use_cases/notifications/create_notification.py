import json
import logging
from dataclasses import dataclass

from libs.result import Result, Error, Return
from src.domain.notification import Notification
from src.adapters.services.workers.celery.task_queues.email_task_queue import (
    send_notification_email_task,
)

logger = logging.getLogger(__name__)


@dataclass
class CreateNotificationCommand:
    title: str
    body: str
    type: str = "admin"
    user_id: str | None = None
    template: str = "classic"


@dataclass
class CreateNotificationResult:
    id: str
    title: str
    body: str
    type: str
    created_at: str
    emails_queued: int = 0


class CreateNotificationUseCase:
    def __init__(self, unit_of_work, redis_service):
        self.unit_of_work = unit_of_work
        self.redis_service = redis_service

    async def execute(
        self, command: CreateNotificationCommand
    ) -> Result[CreateNotificationResult, Error]:
        """
        Create a notification and queue the matching templated email.

        Targeted notifications email the single recipient; broadcasts fan out
        one email task per active user via Celery.

        Args:
            command: CreateNotificationCommand with title, body, type and optional user_id

        Returns:
            Result containing CreateNotificationResult or Error
        """
        notif = Notification(
            user_id=command.user_id,
            title=command.title,
            body=command.body,
            type=command.type,
        )
        emails_queued = 0
        async with self.unit_of_work as uow:
            await uow.notification_repository.create(notif)

            try:
                recipients = []
                if command.user_id:
                    result = await uow.user_repository.find_by_id(command.user_id)
                    if result.is_ok() and result.ok_value:
                        recipients = [result.ok_value]
                else:
                    recipients = await uow.user_repository.find_all_active()

                for user in recipients:
                    send_notification_email_task.delay(
                        email=user.email,
                        username=user.username or "User",
                        title=command.title,
                        body=command.body,
                        notification_type=command.type,
                        template=command.template,
                    )
                emails_queued = len(recipients)
            except Exception as e:
                logger.warning(f"Failed to queue notification emails: {e}")

        # Publish to Redis for SSE delivery
        try:
            channel = "notifications:broadcast"
            if command.user_id:
                channel = f"notifications:user:{command.user_id}"

            await self.redis_service.publish(
                channel,
                json.dumps(
                    {
                        "id": notif.id,
                        "title": notif.title,
                        "body": notif.body,
                        "type": notif.type,
                        "created_at": (
                            notif.created_at.isoformat()
                            if hasattr(notif.created_at, "isoformat")
                            else str(notif.created_at)
                        ),
                    },
                    default=str,
                ),
            )
        except Exception as e:
            logger.warning(f"Failed to publish notification to Redis: {e}")

        return Return.ok(
            CreateNotificationResult(
                id=notif.id,
                title=notif.title,
                body=notif.body,
                type=notif.type,
                created_at=(
                    notif.created_at.isoformat()
                    if hasattr(notif.created_at, "isoformat")
                    else str(notif.created_at)
                ),
                emails_queued=emails_queued,
            )
        )
