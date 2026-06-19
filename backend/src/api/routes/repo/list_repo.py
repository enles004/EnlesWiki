from fastapi import APIRouter, Depends, status

from src.app.use_cases.repos.list_repos import ListReposUseCase, ListReposCommand
from src.dependencies import get_unit_of_work
from src.api.schemas.repos import RepoResponse
from src.api.auth import get_current_user_id
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponseWithMetadata

router = APIRouter()


@router.get("/repos", response_model=ApiResponseWithMetadata[list[RepoResponse]])
async def list_repos(
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = ListReposUseCase(unit_of_work)
    command = ListReposCommand(user_id=user_id)
    result = await use_case.execute(command)

    if result.is_err():
        error = result.err_value
        if error.code == "user_github_not_found":
            raise ClientError(
                base_error=error,
                status_code=status.HTTP_404_NOT_FOUND,
            )
        raise ServerError(
            base_error=error,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return ApiResponseWithMetadata(
        message="Repos retrieved successfully",
        status=status.HTTP_200_OK,
        data=[RepoResponse(**repo.__dict__) for repo in result.ok_value.repos],
        metadata={"total_items": len(result.ok_value.repos)},
    )
