import logging

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from libs.result import is_err
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse, ApiResponseWithMetadata
from src.api.auth import get_current_admin_user
from src.api.routes.admin.audit_log import record_admin_action
from src.dependencies import get_unit_of_work, get_redis_service
from src.adapters.services.mail_service import (
    template_env,
    NOTIFICATION_EMAIL_TEMPLATES,
)
from src.app.use_cases.notifications.create_notification import (
    CreateNotificationUseCase,
    CreateNotificationCommand,
    CreateNotificationResult,
)

router = APIRouter()
logger = logging.getLogger(__name__)

TEMPLATE_PATTERN = "^(classic|minimal|announcement|alert)$"


class CreateNotificationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    body: str = Field(default="", max_length=1024)
    type: str = Field(default="admin", pattern="^(system|admin)$")
    user_id: str | None = Field(default=None)
    template: str = Field(default="classic", pattern=TEMPLATE_PATTERN)


class PreviewNotificationRequest(BaseModel):
    title: str = Field(default="", max_length=255)
    body: str = Field(default="", max_length=1024)
    type: str = Field(default="admin", pattern="^(system|admin)$")
    username: str = Field(default="username", max_length=255)
    template: str = Field(default="classic", pattern=TEMPLATE_PATTERN)


class PreviewNotificationResult(BaseModel):
    subject: str
    html: str


@router.post("/notifications", response_model=ApiResponse[CreateNotificationResult])
async def create_notification(
    body: CreateNotificationRequest,
    admin_id: str = Depends(get_current_admin_user),
    unit_of_work=Depends(get_unit_of_work),
    redis_service=Depends(get_redis_service),
):
    use_case = CreateNotificationUseCase(unit_of_work, redis_service)
    result = await use_case.execute(
        CreateNotificationCommand(
            title=body.title,
            body=body.body,
            type=body.type,
            user_id=body.user_id,
            template=body.template,
        )
    )

    if is_err(result):
        raise ServerError(base_error=result.err_value)

    notification = result.ok_value

    await record_admin_action(
        admin_id=admin_id,
        action="notification.create",
        target_type="notification",
        target_id=notification.id,
        details={
            "title": notification.title,
            "target": body.user_id or "broadcast",
            "emails_queued": notification.emails_queued,
        },
    )

    return ApiResponse(
        message="Notification created",
        status=status.HTTP_201_CREATED,
        data=notification,
    )

class AdminNotificationItem(BaseModel):
    id: str
    title: str
    body: str
    type: str
    user_id: str | None
    created_at: str

@router.get("/notifications", response_model=ApiResponseWithMetadata[list[AdminNotificationItem]])
async def list_notifications(
    page: int = 1,
    page_size: int = 20,
    admin_id: str = Depends(get_current_admin_user),
    unit_of_work=Depends(get_unit_of_work),
):
    from src.api.schemas.common import ApiResponseWithMetadata
    async with unit_of_work as uow:
        items, total = await uow.notification_repository.find_all(page=page, page_size=page_size)
        
        return ApiResponseWithMetadata(
            message="Notification history retrieved",
            status=status.HTTP_200_OK,
            data=[
                AdminNotificationItem(
                    id=n.id,
                    title=n.title,
                    body=n.body,
                    type=n.type,
                    user_id=n.user_id,
                    created_at=n.created_at.isoformat(),
                ) for n in items
            ],
            metadata={
                "page": page,
                "page_size": page_size,
                "total": total,
            }
        )

@router.post(
    "/notifications/preview",
    response_model=ApiResponse[PreviewNotificationResult],
)
async def preview_notification_email(
    body: PreviewNotificationRequest,
    admin_id: str = Depends(get_current_admin_user),
):
    """
    Render the notification email template for an admin-side live preview.

    Uses the exact Jinja template and subject format the mail worker sends,
    so what the admin sees is what the recipient gets.
    """
    template_file = NOTIFICATION_EMAIL_TEMPLATES.get(
        body.template, NOTIFICATION_EMAIL_TEMPLATES["classic"]
    )
    template = template_env.get_template(f"{template_file}.html")
    html = template.render(
        title=body.title or "Notification title",
        body=body.body or "Notification body goes here.",
        type=body.type,
        username=body.username,
    )

    return ApiResponse(
        message="Preview rendered",
        status=status.HTTP_200_OK,
        data=PreviewNotificationResult(
            subject=f"[EnlesWiki] {body.title or 'Notification title'}",
            html=html,
        ),
    )
