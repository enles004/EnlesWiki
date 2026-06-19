import logging
from fastapi import APIRouter, Depends, status, Response, BackgroundTasks, Request
from pydantic import BaseModel, EmailStr

from libs.result import is_err
from libs.result import Error
from src.api.error import ClientError, ServerError
from src.app.use_cases.auth.forgot_password import (
    ForgotPasswordUseCase,
    ForgotPasswordCommand,
)
from src.dependencies import (
    get_unit_of_work,
    get_mail_service,
    get_redis_service,
)
from src.api.schemas.common import ApiResponse

router = APIRouter()

logger = logging.getLogger(__name__)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


@router.post("/auth/forgot-password", response_model=ApiResponse[bool])
async def forgot_password(
    body: ForgotPasswordRequest,
    request: Request,
    unit_of_work=Depends(get_unit_of_work),
    mail_service=Depends(get_mail_service),
    redis_service=Depends(get_redis_service),
):
    # Rate limiting handled centrally by RateLimitMiddleware.
    logger.info(f"Request Forgot Password: {body.email}")

    command = ForgotPasswordCommand(email=body.email)
    use_case = ForgotPasswordUseCase(unit_of_work, mail_service, redis_service)

    result = await use_case.execute(command)

    if is_err(result):
        error = result.value
        if error.code.startswith("rate_limit"):
            raise ClientError(
                base_error=error, status_code=status.HTTP_429_TOO_MANY_REQUESTS
            )
        raise ServerError(base_error=result.value)

    return ApiResponse(
        message="If an account with that email exists, we sent you an OTP.",
        status=status.HTTP_200_OK,
        data=True,
    )
