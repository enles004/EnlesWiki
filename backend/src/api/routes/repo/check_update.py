from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from src.api.auth import get_current_user_id
from src.api.error import ServerError
from src.app.use_cases.repos.check_update import (
    CheckRepoUpdateUseCase,
    CheckRepoUpdateCommand,
)
from src.dependencies import get_unit_of_work, get_github_service

router = APIRouter()


class CheckUpdateResponse(BaseModel):
    repo_id: str
    current_hash: str | None
    latest_hash: str
    update_available: bool


@router.post(
    "/repos/{repo_id}/check-update", response_model=CheckUpdateResponse
)
async def check_repo_update(
    repo_id: str,
    user_id=Depends(get_current_user_id),
    uow=Depends(get_unit_of_work),
    github_service=Depends(get_github_service),
):
    use_case = CheckRepoUpdateUseCase(uow, github_service)
    command = CheckRepoUpdateCommand(user_id=user_id, repo_id=repo_id)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    res = result.ok_value
    return CheckUpdateResponse(
        repo_id=res.repo_id,
        current_hash=res.current_hash,
        latest_hash=res.latest_hash,
        update_available=res.update_available,
    )
