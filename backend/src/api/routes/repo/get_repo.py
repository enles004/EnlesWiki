from fastapi import APIRouter, status, Depends

from src.app.use_cases.repos.get_repo import GetRepoUseCase, GetRepoCommand
from src.dependencies import get_unit_of_work
from src.api.schemas.repos import RepoResponse
from src.api.auth import get_user_with_repo_access
from src.api.schemas.common import ApiResponse

router = APIRouter()


@router.get(
    "/repos/{repo_id}",
    response_model=ApiResponse[RepoResponse],
    status_code=status.HTTP_200_OK,
)
async def get_repo(
    repo_id: str,
    user_id=Depends(get_user_with_repo_access),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = GetRepoUseCase(unit_of_work)
    command = GetRepoCommand(user_id=user_id, repo_id=repo_id)
    result = await use_case.execute(command)

    return ApiResponse(
        message="Repo retrieved successfully",
        status=status.HTTP_200_OK,
        data=RepoResponse(**result.ok_value.repo.__dict__),
    )
