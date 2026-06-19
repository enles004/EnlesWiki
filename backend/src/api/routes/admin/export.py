import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from src.api.auth import get_current_admin_user
from src.dependencies import get_unit_of_work
from src.app.use_cases.admin.export import (
    ExportReposCSVUseCase,
    ExportUsersCSVUseCase,
    ExportLLMUsageCSVUseCase,
    ExportLLMUsageCommand,
)
from src.api.error import ServerError

router = APIRouter()


@router.get("/repos/export")
async def export_repos_csv(
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    use_case = ExportReposCSVUseCase(unit_of_work)
    result = await use_case.execute()

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return StreamingResponse(
        result.ok_value,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=repos.csv"},
    )


@router.get("/users/export")
async def export_users_csv(
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    use_case = ExportUsersCSVUseCase(unit_of_work)
    result = await use_case.execute()

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return StreamingResponse(
        result.ok_value,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=users.csv"},
    )


@router.get("/llm-usage/export")
async def export_llm_usage_csv(
    date_from: str | None = None,
    date_to: str | None = None,
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    use_case = ExportLLMUsageCSVUseCase(unit_of_work)
    command = ExportLLMUsageCommand(date_from=date_from, date_to=date_to)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return StreamingResponse(
        result.ok_value,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=llm-usage.csv"},
    )
