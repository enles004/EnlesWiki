import asyncio
import logging

from src.dependencies import get_mail_service
from ..celery_worker import worker
from ..task_names import (
    send_otp_email,
    send_index_notification as send_index_notification_name,
)

logger = logging.getLogger(__name__)


@worker.task(
    name=send_otp_email,
    bind=True,
    queue="email_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 5},
)
def email_task_queue(
    self,
    email: str,
    name: str,
    otp: str,
):
    try:
        mail_service = get_mail_service()

        # mail_service.send_otp_email is async, so run in event loop
        asyncio.run(mail_service.send_otp_email(email, name, otp))

        return {"status": "success", "email": email}

    except Exception as exc:
        logger.error(f"FATAL EMAIL WORKER ERROR: {exc}")
        raise exc


@worker.task(
    name=send_index_notification_name,
    bind=True,
    queue="email_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 5},
)
def send_index_notification_task(
    self,
    email: str,
    repo_name: str,
    status: str,
    details: str,
):
    try:
        mail_service = get_mail_service()
        asyncio.run(
            mail_service.send_index_notification(email, repo_name, status, details)
        )
        return {"status": "success", "email": email}
    except Exception as exc:
        logger.error(f"FATAL INDEX NOTIFICATION ERROR: {exc}")
        raise exc


@worker.task(
    name="notifications.send_notification_email",
    bind=True,
    queue="email_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 5},
)
def send_notification_email_task(
    self,
    email: str,
    username: str,
    title: str,
    body: str,
    notification_type: str = "system",
    template: str = "classic",
):
    try:
        mail_service = get_mail_service()
        asyncio.run(
            mail_service.send_notification_email(
                email=email,
                username=username,
                title=title,
                body=body,
                notification_type=notification_type,
                template=template,
            )
        )
        return {"status": "success", "email": email}
    except Exception as exc:
        logger.error(f"FATAL NOTIFICATION EMAIL ERROR: {exc}")
        raise exc
