import logging
from fastapi import APIRouter, Response
from pydantic import BaseModel
from src.api.schemas.common import ApiResponse

router = APIRouter()

logger = logging.getLogger(__name__)


class LogoutResponse(BaseModel):
    message: str = "Logged out successfully"


@router.post("/auth/logout", response_model=ApiResponse[LogoutResponse])
async def logout(response: Response):
    logger.info("Logout request received")

    # Delete the cookie
    response.delete_cookie(
        key="token",
        httponly=True,
        secure=True,
        samesite="strict",
    )

    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        secure=True,
        samesite="strict",
    )

    logger.info("Logout successful - cookie deleted")
    return ApiResponse(
        message="Logged out successfully",
        status=200,
        data=LogoutResponse(message="Logged out successfully"),
    )
