from fastapi import APIRouter, Depends
from fastapi import status as http_status

from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.app.use_cases.admin.repos import (
    ListAdminReposUseCase,
    ListReposCommand,
    ReindexRepoUseCase,
    ReindexRepoCommand,
)
from src.app.use_cases.admin.llm_usage import GetRepoLLMStatsUseCase
from src.dependencies import get_unit_of_work
from src.api.auth import get_current_admin_user
from src.api.routes.admin.audit_log import record_admin_action

router = APIRouter()


@router.get("/repos")
async def list_repos(
    search: str | None = None,
    repo_status: str | None = None,
    page: int = 1,
    page_size: int = 20,
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    command = ListReposCommand(
        search=search, status=repo_status, page=page, page_size=page_size
    )
    use_case = ListAdminReposUseCase(unit_of_work)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return ApiResponse(
        message="Repos retrieved successfully",
        status=http_status.HTTP_200_OK,
        data=PaginatedResponse(
            items=result.ok_value.repos,
            total=result.ok_value.total,
            page=page,
            page_size=page_size,
        ),
    )


@router.post("/repos/{repo_id}/reindex")
async def reindex_repo(
    repo_id: str,
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    """Trigger a full re-index of a repository."""
    command = ReindexRepoCommand(repo_id=repo_id, admin_id=admin_id)
    use_case = ReindexRepoUseCase(unit_of_work)
    result = await use_case.execute(command)

    if result.is_err():
        error = result.err_value
        if error.code == "repo_not_found":
            raise ClientError(
                base_error=error, status_code=http_status.HTTP_404_NOT_FOUND
            )
        raise ServerError(base_error=error)

    await record_admin_action(
        admin_id=admin_id,
        action="repo.reindex",
        target_type="repo",
        target_id=repo_id,
    )

    return ApiResponse(
        message="Reindex triggered successfully",
        status=http_status.HTTP_200_OK,
        data={"repo_id": repo_id},
    )


@router.get("/repos/{repo_id}/llm-stats")
async def get_repo_llm_stats(
    repo_id: str,
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    """Return aggregated LLM usage stats for a specific repository."""
    use_case = GetRepoLLMStatsUseCase(unit_of_work)
    result = await use_case.execute(repo_id=repo_id)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return ApiResponse(
        message="LLM stats retrieved",
        status=http_status.HTTP_200_OK,
        data=result.ok_value,
    )
