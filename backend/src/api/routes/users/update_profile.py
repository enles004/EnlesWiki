import logging

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from libs.result import is_err
from src.api.error import ClientError, ServerError
from src.api.auth import get_current_user_id
from src.dependencies import get_unit_of_work
from src.api.schemas.common import ApiResponse
from src.app.use_cases.users.update_profile import (
    UpdateUserProfileUseCase,
    UpdateUserProfileCommand,
)

router = APIRouter()
logger = logging.getLogger(__name__)


class UpdateProfileRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)


@router.patch("/users/me", response_model=ApiResponse[dict])
async def update_profile(
    body: UpdateProfileRequest,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = UpdateUserProfileUseCase(unit_of_work)
    result = await use_case.execute(UpdateUserProfileCommand(
        user_id=user_id,
        username=body.username,
    ))

    if is_err(result):
        err = result.err_value
        if err.code == "user_not_found":
            raise ClientError(base_error=err, status_code=status.HTTP_404_NOT_FOUND)
        raise ServerError(base_error=err)

    return ApiResponse(
        message="Profile updated",
        status=status.HTTP_200_OK,
        data={},
    )
