import logging
from datetime import datetime

from fastapi import APIRouter, Depends, status

from src.api.auth import get_current_admin_user
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.app.use_cases.admin.audit_log_use_case import (
    AuditLogUseCase,
    AuditLogFilter,
)
from src.dependencies import get_audit_log_repository, get_unit_of_work

router = APIRouter()
logger = logging.getLogger(__name__)


async def record_admin_action(
    admin_id: str,
    action: str,
    target_type: str,
    target_id: str | None = None,
    details: dict | None = None,
) -> None:
    """
    Persist an admin action to the audit log.

    Best-effort: failures are logged and swallowed so audit recording
    never breaks the admin action itself.

    Args:
        admin_id: ID of the admin performing the action
        action: Action name, e.g. "user.block", "repo.reindex"
        target_type: Entity type acted on, e.g. "user", "repo"
        target_id: ID of the affected entity, if any
        details: Extra context stored as JSONB
    """
    try:
        from src.dependencies import get_session_factory
        from src.domain.audit_log import AuditLog

        session = get_session_factory()()
        try:
            session.add(
                AuditLog(
                    admin_id=admin_id,
                    action=action,
                    target_type=target_type,
                    target_id=target_id,
                    details=details or {},
                )
            )
            await session.commit()
        finally:
            await session.close()
    except Exception as e:
        logger.warning(f"Failed to record audit log ({action}): {e}")


from pydantic import BaseModel, Field

class AuditLogResponse(BaseModel):
    id: str
    admin_id: str
    action: str
    target_type: str
    target_id: str | None = None
    details: dict
    created_at: datetime

@router.get("/audit-log", response_model=ApiResponse[PaginatedResponse[AuditLogResponse]])
async def list_audit_log(
    admin_id_filter: str | None = None,
    action: str | None = None,
    target_type: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
    audit_log_repo=Depends(get_audit_log_repository),
    admin_id: str = Depends(get_current_admin_user),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = AuditLogUseCase(audit_log_repo)
    query_filter = AuditLogFilter(
        admin_id=admin_id_filter,
        action=action,
        target_type=target_type,
        date_from=date_from,
        date_to=date_to,
    )
    result = await use_case.list_logs(query_filter, page, page_size)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    logs, total = result.ok_value
    
    # Map admin_id to user names
    admin_ids = list({log.admin_id for log in logs})
    user_names = {}
    async with unit_of_work as uow:
        for aid in admin_ids:
            user_result = await uow.user_repository.find_by_id(aid)
            if user_result.is_ok():
                user = user_result.ok_value
                user_names[aid] = user.username or user.email
            else:
                user_names[aid] = aid

    mapped_logs = []
    for log in logs:
        mapped_logs.append(
            AuditLogResponse(
                id=log.id,
                admin_id=user_names.get(log.admin_id, log.admin_id),
                action=log.action,
                target_type=log.target_type,
                target_id=log.target_id,
                details=log.details,
                created_at=log.created_at,
            )
        )

    return ApiResponse(
        message="Audit log retrieved",
        status=status.HTTP_200_OK,
        data=PaginatedResponse(
            items=mapped_logs,
            total=total,
            page=page,
            page_size=page_size,
        ),
    )
