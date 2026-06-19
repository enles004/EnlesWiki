from fastapi import APIRouter, Depends, status

from src.app.use_cases.repos.get_logs import GetRepoLogsCommand, GetRepoLogsUseCase
from src.dependencies import get_unit_of_work
from src.api.auth import get_user_with_repo_access
from src.api.schemas.common import ApiResponseWithMetadata
from src.api.schemas.repos import IngestionJobLog

router = APIRouter()


@router.get(
    "/repos/{repo_id}/logs", response_model=ApiResponseWithMetadata[IngestionJobLog]
)
async def get_repo_logs(
    repo_id: str,
    user_id=Depends(get_user_with_repo_access),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = GetRepoLogsUseCase(unit_of_work)
    command = GetRepoLogsCommand(user_id=user_id, repo_id=repo_id)
    result = await use_case.execute(command)

    return ApiResponseWithMetadata(
        message="Repo logs retrieved successfully",
        status=status.HTTP_200_OK,
        data=IngestionJobLog(**result.ok_value.logs.__dict__),
        metadata={},
    )
