import logging
from typing import Optional

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from libs.result import is_err
from src.api.error import ClientError, ServerError
from src.app.use_cases.users.get_me import GetUserMeUseCase, GetUserMeCommand
from src.dependencies import get_unit_of_work
from src.api.auth import get_current_user_id
from src.api.schemas.common import ApiResponse

router = APIRouter()


logger = logging.getLogger(__name__)


class UserMeResponse(BaseModel):
    id: str
    username: str
    email: str
    active: bool
    role: str
    has_github_linked: bool
    github_username: Optional[str] = None
    github_email: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: str
    updated_at: str


@router.get("/users/me", response_model=ApiResponse[UserMeResponse])
async def get_me(
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    logger.info(f"Request: get_me for user_id='{user_id}'")

    command = GetUserMeCommand(user_id=user_id)
    use_case = GetUserMeUseCase(unit_of_work)

    result = await use_case.execute(command)

    if is_err(result):
        error = result.err_value
        if error.code == "user_not_found":
            raise ClientError(base_error=error, status_code=status.HTTP_404_NOT_FOUND)
        raise ServerError(base_error=error)

    result_value = result.ok_value

    data = UserMeResponse(
        id=result_value.user["id"],
        username=result_value.user["username"],
        email=result_value.user["email"],
        active=result_value.user["active"],
        role=result_value.user.get("role", "user"),
        has_github_linked=result_value.has_github_linked,
        github_username=result_value.github_username,
        github_email=result_value.github_email,
        avatar_url=result_value.avatar_url,
        created_at=result_value.user["created_at"],
        updated_at=result_value.user["updated_at"],
    )

    return ApiResponse(
        message="User details retrieved successfully",
        status=status.HTTP_200_OK,
        data=data,
    )
