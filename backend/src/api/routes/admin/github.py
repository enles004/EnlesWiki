from fastapi import APIRouter, Depends, status

from src.api.auth import get_current_admin_user
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse
from src.app.use_cases.admin.github_connections import ListGitHubConnectionsUseCase
from src.dependencies import get_unit_of_work

router = APIRouter()


@router.get("/github-connections")
async def list_github_connections(
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    use_case = ListGitHubConnectionsUseCase(unit_of_work)
    result = await use_case.execute()

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return ApiResponse(
        message="GitHub connections retrieved",
        status=status.HTTP_200_OK,
        data={
            "items": result.ok_value.connections,
            "total": result.ok_value.total,
        },
    )
