from fastapi import APIRouter, Depends, status
from src.api.auth import get_current_user_id
from src.dependencies import get_unit_of_work
from src.app.use_cases.chat.delete_session import (
    DeleteChatSessionUseCase,
    DeleteChatSessionCommand,
)
from src.api.schemas.common import ApiResponse

router = APIRouter()


@router.delete("/sessions/{session_id}", response_model=ApiResponse[None])
async def delete_session(
    session_id: str,
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = DeleteChatSessionUseCase(unit_of_work=unit_of_work)
    command = DeleteChatSessionCommand(user_id=user_id, session_id=session_id)
    result = await use_case.execute(command)

    if result.is_err():
        return ApiResponse(
            message=result.err_value.message,
            status=status.HTTP_400_BAD_REQUEST,
            data=None,
        )

    return ApiResponse(message="Session deleted", status=status.HTTP_200_OK, data=None)
