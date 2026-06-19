import logging
from typing import List

from fastapi import APIRouter, Depends, status

from libs.result import is_err
from src.api.error import ClientError, ServerError
from src.app.use_cases.github.list_repo_from_github import (
    ListReposFromGitHubUseCase,
    ListReposFromGitHubCommand,
)
from src.dependencies import get_unit_of_work, get_github_service
from src.api.auth import get_current_user_id
from src.api.schemas.common import ApiResponseWithMetadata

router = APIRouter()

logger = logging.getLogger(__name__)


@router.get("/github/repos", response_model=ApiResponseWithMetadata[List[dict]])
async def list_repos_from_github(
    sync: bool = False,
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
    github_service=Depends(get_github_service),
):
    logger.info(f"Request: list_repos_from_github for user_id='{user_id}', sync={sync}")

    command = ListReposFromGitHubCommand(user_id=user_id, sync=sync)

    use_case = ListReposFromGitHubUseCase(unit_of_work, github_service)

    result = await use_case.execute(command)

    if is_err(result):
        error = result.err_value
        if error.code in ["github_not_linked"]:
            raise ClientError(base_error=error, status_code=status.HTTP_400_BAD_REQUEST)
        raise ServerError(base_error=error)

    result_value = result.ok_value
    logger.info(f"Result: {len(result_value.repos)} repositories")

    return ApiResponseWithMetadata(
        message="Repositories retrieved successfully",
        status=status.HTTP_200_OK,
        data=result_value.repos,
        metadata={"synced_at": result_value.synced_at},
    )
