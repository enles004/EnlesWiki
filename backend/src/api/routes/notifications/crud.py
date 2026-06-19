import logging

from fastapi import APIRouter, Depends, status, Query

from libs.result import is_err
from src.api.error import ClientError, ServerError
from src.api.auth import get_current_user_id
from src.dependencies import get_unit_of_work
from src.api.schemas.common import ApiResponse, ApiResponseWithMetadata
from src.app.use_cases.notifications.get_notifications import (
    GetNotificationsUseCase,
    GetNotificationsCommand,
    NotificationItem,
)
from src.app.use_cases.notifications.mark_read import (
    MarkNotificationReadUseCase,
    MarkNotificationReadCommand,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/notifications", response_model=ApiResponseWithMetadata[list[NotificationItem]])
async def list_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False),
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = GetNotificationsUseCase(unit_of_work)
    result = await use_case.execute(GetNotificationsCommand(
        user_id=user_id,
        page=page,
        page_size=page_size,
        unread_only=unread_only,
    ))

    if is_err(result):
        raise ServerError(base_error=result.err_value)

    res = result.ok_value
    return {
        "message": "Notifications retrieved",
        "status": status.HTTP_200_OK,
        "data": res.items,
        "metadata": {
            "page": page,
            "page_size": page_size,
            "total": res.total,
            "unread_count": res.unread_count,
        },
    }


@router.put("/notifications/{notification_id}/read", response_model=ApiResponse[dict])
async def mark_notification_read(
    notification_id: str,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = MarkNotificationReadUseCase(unit_of_work)
    result = await use_case.execute(MarkNotificationReadCommand(
        notification_id=notification_id,
        user_id=user_id,
    ))

    if is_err(result):
        raise ClientError(
            base_error=result.err_value,
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse(
        message="Notification marked as read",
        status=status.HTTP_200_OK,
        data={},
    )
