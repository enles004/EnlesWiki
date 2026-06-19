import logging
from fastapi import APIRouter, Depends, status, Request
from pydantic import BaseModel, EmailStr

from libs.result import is_err
from libs.result import Error
from src.api.error import ClientError, ServerError
from src.app.use_cases.auth.verify_otp import VerifyOtpUseCase, VerifyOtpCommand
from src.dependencies import (
    get_unit_of_work,
    get_auth_service,
    get_redis_service,
)
from src.api.schemas.common import ApiResponse

router = APIRouter()

logger = logging.getLogger(__name__)


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str


class VerifyOtpResponse(BaseModel):
    reset_token: str


@router.post("/auth/verify-otp", response_model=ApiResponse[VerifyOtpResponse])
async def verify_otp(
    body: VerifyOtpRequest,
    request: Request,
    unit_of_work=Depends(get_unit_of_work),
    auth_service=Depends(get_auth_service),
    redis_service=Depends(get_redis_service),
):
    # Rate limiting handled centrally by RateLimitMiddleware.
    logger.info(f"Verify OTP Request: {body.email}")

    command = VerifyOtpCommand(email=body.email, otp=body.otp)
    use_case = VerifyOtpUseCase(unit_of_work, auth_service, redis_service)

    result = await use_case.execute(command)

    if is_err(result):
        error = result.value
        if error.code == "invalid_otp":
            raise ClientError(base_error=error, status_code=status.HTTP_400_BAD_REQUEST)
        raise ServerError(base_error=error)

    return ApiResponse(
        message="OTP Verified",
        status=status.HTTP_200_OK,
        data=VerifyOtpResponse(reset_token=result.value["reset_token"]),
    )
