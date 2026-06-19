from fastapi import APIRouter, Request, Response, Depends
from pydantic import BaseModel

from src.app.use_cases.auth.refresh_token import (
    RefreshTokenCommand,
    RefreshTokenUseCase,
)
from src.dependencies import get_auth_service
from libs.result import is_err
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse

router = APIRouter()


class RefreshTokenResponse(BaseModel):
    message: str


@router.post("/auth/refresh", response_model=ApiResponse[RefreshTokenResponse])
async def refresh_token(
    request: Request, response: Response, auth_service=Depends(get_auth_service)
):
    refresh_token = request.cookies.get("refresh_token")
    command = RefreshTokenCommand(
        refresh_token=refresh_token,
    )
    use_case = RefreshTokenUseCase(auth_service=auth_service)
    result = await use_case.execute(command)
    if is_err(result):
        error = result.value
        if error.code == "invalid_token":
            raise ClientError(base_error=error, status_code=401)
        raise ServerError(base_error=error)

    result_value = result.value
    response.set_cookie(
        key="token",
        value=result_value.token,
        httponly=True,
        secure=False,  # Set to True in production
        samesite="strict",
        max_age=7 * 24 * 60 * 60,  # 7 days
    )

    response.set_cookie(
        key="refresh_token",
        value=result_value.refresh_token,
        httponly=True,
        secure=False,  # Set to True in production
        samesite="strict",
        max_age=30 * 24 * 60 * 60,  # 30 days
    )

    return ApiResponse(
        message="Token refreshed successfully",
        status=200,
        data=RefreshTokenResponse(message="Token refreshed successfully"),
    )
