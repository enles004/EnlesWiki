from fastapi import APIRouter, Depends, status

from libs.result import Error
from src.api.auth import get_current_admin_user
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.app.use_cases.admin.chat_sessions import (
    ListChatSessionsUseCase,
    ListChatSessionsCommand,
    DeleteChatSessionUseCase,
    GetChatSessionMessagesUseCase,
)
from src.adapters.storage.mongo import get_mongo_db
from src.api.routes.admin.audit_log import record_admin_action

router = APIRouter()


@router.get("/chat-sessions")
async def list_chat_sessions(
    user_id: str | None = None,
    repo_id: str | None = None,
    page: int = 1,
    page_size: int = 20,
    admin_id: str = Depends(get_current_admin_user),
):
    mongo_db = get_mongo_db()
    command = ListChatSessionsCommand(
        user_id=user_id, repo_id=repo_id, page=page, page_size=page_size
    )
    use_case = ListChatSessionsUseCase(mongo_db)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return ApiResponse(
        message="Chat sessions retrieved",
        status=status.HTTP_200_OK,
        data=PaginatedResponse(
            items=result.ok_value.sessions,
            total=result.ok_value.total,
            page=page,
            page_size=page_size,
        ),
    )


@router.get("/chat-sessions/{session_id}")
async def get_chat_session(
    session_id: str,
    admin_id: str = Depends(get_current_admin_user),
):
    mongo_db = get_mongo_db()
    use_case = GetChatSessionMessagesUseCase(mongo_db)
    result = await use_case.execute(session_id)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    messages = result.ok_value
    if not messages:
        raise ClientError(
            base_error=Error(
                code="session_not_found", message="Chat session not found"
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse(
        message="Session retrieved",
        status=status.HTTP_200_OK,
        data={"messages": messages},
    )


@router.delete("/chat-sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat_session(
    session_id: str,
    admin_id: str = Depends(get_current_admin_user),
):
    mongo_db = get_mongo_db()
    use_case = DeleteChatSessionUseCase(mongo_db)
    result = await use_case.execute(session_id)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    await record_admin_action(
        admin_id=admin_id,
        action="chat_session.delete",
        target_type="chat_session",
        target_id=session_id,
    )
