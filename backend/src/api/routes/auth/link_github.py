import logging
from fastapi import APIRouter, Depends, status

from libs.result import is_err
from src.api.auth import get_current_user_id
from src.api.error import ClientError, ServerError
from src.api.schemas.auth import (
    LinkGithubAccountRequest,
    UserGithubResponse,
)
from src.app.use_cases.auth.link_github_account import (
    LinkGithubAccountUseCase,
    LinkGithubAccountCommand,
)
from src.dependencies import get_unit_of_work, get_github_service
from src.app.services.github import GitHub
from src.api.schemas.common import ApiResponse

router = APIRouter()

logger = logging.getLogger(__name__)


@router.post("/auth/link-github", response_model=ApiResponse[UserGithubResponse])
async def link_github_account(
    body: LinkGithubAccountRequest,
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
    github_service: GitHub = Depends(get_github_service),
):
    logger.info(f"Link GitHub account request for user_id='{user_id}'")

    command = LinkGithubAccountCommand(user_id=user_id, github_token=body.github_token)

    use_case = LinkGithubAccountUseCase(unit_of_work, github_service)

    result = await use_case.execute(command)

    if result.is_err():
        error = result.err_value
        if error.code in [
            "invalid_github_token",
            "github_account_already_linked",
        ]:
            raise ClientError(base_error=error, status_code=status.HTTP_400_BAD_REQUEST)
        raise ServerError(base_error=error)

    result_value = result.ok_value
    logger.info(
        f"Successfully linked GitHub account for user_id='{user_id}', github_username='{result_value.user_github.github_username}'"
    )

    return ApiResponse(
        message="GitHub account linked successfully",
        status=status.HTTP_200_OK,
        data=result_value.user_github,
    )
