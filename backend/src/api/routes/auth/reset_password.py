import logging
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, constr

from libs.result import is_err
from src.api.error import ClientError, ServerError
from src.app.use_cases.auth.reset_password import (
    ResetPasswordUseCase,
    ResetPasswordCommand,
)
from src.dependencies import get_unit_of_work, get_auth_service
from src.api.schemas.common import ApiResponse

router = APIRouter()

logger = logging.getLogger(__name__)


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: constr(min_length=8)


@router.post("/auth/reset-password", response_model=ApiResponse[bool])
async def reset_password(
    body: ResetPasswordRequest,
    unit_of_work=Depends(get_unit_of_work),
    auth_service=Depends(get_auth_service),
):
    logger.info("Reset Password Request")

    command = ResetPasswordCommand(token=body.token, new_password=body.new_password)
    use_case = ResetPasswordUseCase(unit_of_work, auth_service)

    result = await use_case.execute(command)

    if is_err(result):
        error = result.value
        if error.code in ["invalid_token", "invalid_token_type"]:
            raise ClientError(base_error=error, status_code=status.HTTP_400_BAD_REQUEST)
        raise ServerError(base_error=error)

    return ApiResponse(
        message="Password reset successfully",
        status=status.HTTP_200_OK,
        data=True,
    )
