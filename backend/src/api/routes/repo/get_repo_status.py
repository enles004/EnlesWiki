from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from src.app.use_cases.repos.get_status import (
    GetRepoStatusUseCase,
    GetRepoStatusCommand,
)
from src.dependencies import get_unit_of_work
from src.api.auth import get_user_with_repo_access
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse

router = APIRouter()


class RepoStatusResponse(BaseModel):
    status: str
    error_log: str = None


@router.get("/repos/{repo_id}/status", response_model=ApiResponse[RepoStatusResponse])
async def get_repo_status(
    repo_id: str,
    user_id=Depends(get_user_with_repo_access),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = GetRepoStatusUseCase(unit_of_work)
    command = GetRepoStatusCommand(user_id=user_id, repo_id=repo_id)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    ok = result.ok_value
    return ApiResponse(
        message="Repo status retrieved successfully",
        status=status.HTTP_200_OK,
        data=RepoStatusResponse(status=ok.status, error_log=ok.error_log),
    )
