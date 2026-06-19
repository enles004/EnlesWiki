import logging
from fastapi import APIRouter, Depends, status

from libs.result import is_err
from src.api.auth import get_current_user_id
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse
from src.app.use_cases.auth.unlink_github_account import (
    UnlinkGithubAccountUseCase,
    UnlinkGithubAccountCommand,
)
from src.dependencies import get_unit_of_work

router = APIRouter()

logger = logging.getLogger(__name__)


@router.delete("/auth/unlink-github", response_model=ApiResponse)
async def unlink_github_account(
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    logger.info(f"Unlink GitHub account request for user_id='{user_id}'")

    command = UnlinkGithubAccountCommand(user_id=user_id)
    use_case = UnlinkGithubAccountUseCase(unit_of_work)
    result = await use_case.execute(command)

    if result.is_err():
        error = result.err_value
        if error.code == "github_not_linked":
            raise ClientError(base_error=error, status_code=status.HTTP_400_BAD_REQUEST)
        raise ServerError(base_error=error)

    return ApiResponse(
        message="GitHub account unlinked successfully",
        status=status.HTTP_200_OK,
        data=None,
    )
