from fastapi import APIRouter, Depends, status

from src.api.auth import get_current_admin_user
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.app.use_cases.admin.jobs import ListAdminJobsUseCase, ListJobsCommand
from src.dependencies import get_unit_of_work

router = APIRouter()


@router.get("/jobs")
async def list_jobs(
    status_filter: str | None = None,
    repo_id: str | None = None,
    page: int = 1,
    page_size: int = 20,
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    command = ListJobsCommand(
        status=status_filter, repo_id=repo_id, page=page, page_size=page_size
    )
    use_case = ListAdminJobsUseCase(unit_of_work)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return ApiResponse(
        message="Jobs retrieved successfully",
        status=status.HTTP_200_OK,
        data=PaginatedResponse(
            items=result.ok_value.jobs,
            total=result.ok_value.total,
            page=page,
            page_size=page_size,
        ),
    )
