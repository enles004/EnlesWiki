from fastapi import APIRouter, status, Depends, HTTPException
import logging

from src.api.auth import get_current_user_id
from src.api.schemas.common import ApiResponse
from src.api.schemas.repos import RepoCreate, RepoResponse
from src.app.use_cases.repos.add_repo_from_github import (
    AddRepoFromGitHubUseCase,
    AddRepoFromGitHubCommand,
)
from src.dependencies import get_unit_of_work

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/repos/add-from-github",
    response_model=ApiResponse[RepoResponse],
    status_code=status.HTTP_201_CREATED,
)
async def add_repo_from_github(
    payload: RepoCreate,
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    logger.info(
        f"[add_repo_from_github] Received request - user_id={user_id}, name={payload.name}"
    )

    # 1. Create Repo
    use_case = AddRepoFromGitHubUseCase(unit_of_work)
    command = AddRepoFromGitHubCommand(
        user_id=user_id,
        name=payload.name,
        git_url=payload.git_url,
        default_branch=payload.default_branch,
    )

    result = await use_case.execute(command)
    if result.is_err():
        error = result.err_value
        if error.code == "user_github_not_found":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=error.message,
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=error.message
        )

    repo = result.ok_value

    return ApiResponse(
        message="Repository added from GitHub successfully",
        status=status.HTTP_201_CREATED,
        data=repo,
    )
