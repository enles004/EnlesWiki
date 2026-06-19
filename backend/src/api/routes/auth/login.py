import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends, status, Response, Request
from pydantic import BaseModel, EmailStr

from libs.result import is_err
from libs.result import Error
from src.api.error import ClientError, ServerError
from src.app.use_cases.auth.login import LoginUseCase, LoginCommand
from src.dependencies import get_unit_of_work, get_auth_service
from src.adapters.services.auth_service import AuthService
from src.api.schemas.common import ApiResponse

router = APIRouter()

logger = logging.getLogger(__name__)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginDataResponse(BaseModel):
    token: str
    refresh_token: str
    user: Dict[str, Any]

    class Config:
        populate_by_name = True


@router.post("/auth/login", response_model=ApiResponse[LoginDataResponse])
async def login(
    body: LoginRequest,
    response: Response,
    request: Request,
    unit_of_work=Depends(get_unit_of_work),
    auth_service: AuthService = Depends(get_auth_service),
):
    # Rate limiting handled centrally by RateLimitMiddleware.
    logger.info(f"Request: {body}")

    command = LoginCommand(email=body.email, password=body.password)

    use_case = LoginUseCase(unit_of_work, auth_service)

    result = await use_case.execute(command)

    if is_err(result):
        error = result.value
        if error.code in ["invalid_credentials", "inactive_account"]:
            raise ClientError(
                base_error=error, status_code=status.HTTP_401_UNAUTHORIZED
            )
        raise ServerError(base_error=error)

    result_value = result.value
    logger.info(f"Result: {result_value}")

    response.set_cookie(
        key="token",
        value=result_value.token,
        httponly=True,
        secure=False,
        samesite="strict",
        max_age=7 * 24 * 60 * 60,  # 7 days
    )

    response.set_cookie(
        key="refresh_token",
        value=result_value.refresh_token,
        httponly=True,
        secure=False,
        samesite="strict",
        max_age=30 * 24 * 60 * 60,  # 30 days
    )

    return ApiResponse(
        message="Login successful",
        status=status.HTTP_200_OK,
        data=LoginDataResponse(
            token=result_value.token,
            refresh_token=result_value.refresh_token,
            user=result_value.user,
        ),
    )
