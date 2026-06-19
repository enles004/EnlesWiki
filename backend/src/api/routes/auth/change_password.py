import logging

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from libs.result import is_err
from src.api.error import ClientError, ServerError
from src.api.auth import get_current_user_id
from src.dependencies import get_unit_of_work, get_auth_service
from src.api.schemas.common import ApiResponse
from src.app.use_cases.auth.change_password import (
    ChangePasswordUseCase,
    ChangePasswordCommand,
)

router = APIRouter()
logger = logging.getLogger(__name__)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


@router.put("/auth/password", response_model=ApiResponse[dict])
async def change_password(
    body: ChangePasswordRequest,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
    auth_service=Depends(get_auth_service),
):
    use_case = ChangePasswordUseCase(unit_of_work, auth_service)
    result = await use_case.execute(ChangePasswordCommand(
        user_id=user_id,
        current_password=body.current_password,
        new_password=body.new_password,
    ))

    if is_err(result):
        err = result.err_value
        if err.code == "user_not_found":
            raise ClientError(base_error=err, status_code=status.HTTP_404_NOT_FOUND)
        if err.code == "invalid_current_password":
            raise ClientError(base_error=err, status_code=status.HTTP_400_BAD_REQUEST)
        raise ServerError(base_error=err)

    return ApiResponse(
        message="Password changed successfully",
        status=status.HTTP_200_OK,
        data={},
    )
