from fastapi import APIRouter, Depends, status
from typing import List
from src.api.auth import get_current_user_id
from src.dependencies import get_unit_of_work
from src.app.use_cases.chat.list_sessions import (
    ListChatSessionsUseCase,
    ListChatSessionsCommand,
)
from src.api.schemas.common import ApiResponse
from pydantic import BaseModel

router = APIRouter()


class SessionHistoryResponse(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str


@router.get(
    "/sessions/{repo_id}", response_model=ApiResponse[List[SessionHistoryResponse]]
)
async def list_sessions(
    repo_id: str,
    page: int = 1,
    per_page: int = 20,
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = ListChatSessionsUseCase(unit_of_work=unit_of_work)
    command = ListChatSessionsCommand(
        user_id=user_id, repo_id=repo_id, page=page, per_page=per_page
    )
    result = await use_case.execute(command)

    if result.is_err():
        return ApiResponse(
            message=result.err_value.message,
            status=status.HTTP_400_BAD_REQUEST,
            data=None,
        )

    sessions = result.ok_value
    return ApiResponse(
        message="Sessions retrieved",
        status=status.HTTP_200_OK,
        data=[
            SessionHistoryResponse(
                id=s.id,
                title=s.title or "Chat Session",
                created_at=s.created_at.isoformat(),
                updated_at=s.updated_at.isoformat(),
            )
            for s in sessions
        ],
    )
