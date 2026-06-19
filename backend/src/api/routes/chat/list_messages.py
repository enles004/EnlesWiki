from typing import List, Any, Optional

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from src.api.auth import get_current_user_id
from src.api.schemas.common import ApiResponse
from src.app.use_cases.chat.list_messages import (
    ListChatMessagesUseCase,
    ListChatMessagesCommand,
)
from src.dependencies import get_unit_of_work

router = APIRouter()


class MessageResponse(BaseModel):
    role: str
    content: str
    context: Optional[List[Any]] = None
    diagrams: Optional[List[Any]] = None
    created_at: str


@router.get("/messages/{session_id}", response_model=ApiResponse[List[MessageResponse]])
async def list_messages(
        session_id: str,
        user_id=Depends(get_current_user_id),
        unit_of_work=Depends(get_unit_of_work),
):
    use_case = ListChatMessagesUseCase(unit_of_work=unit_of_work)
    command = ListChatMessagesCommand(user_id=user_id, session_id=session_id)
    result = await use_case.execute(command)

    if result.is_err():
        return ApiResponse(
            message=result.err_value.message,
            status=status.HTTP_400_BAD_REQUEST,
            data=None,
        )

    messages = result.ok_value
    return ApiResponse(
        message="Messages retrieved",
        status=status.HTTP_200_OK,
        data=[
            MessageResponse(
                role=m.role,
                content=m.content,
                context=m.context,
                diagrams=m.diagrams,
                created_at=m.created_at.isoformat(),
            )
            for m in messages
        ],
    )
