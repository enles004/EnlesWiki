import logging
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from src.api.auth import get_current_admin_user
from src.api.routes.admin.audit_log import record_admin_action
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse
from src.app.use_cases.admin.settings import (
    GetSettingsUseCase,
    UpdateSettingUseCase,
    UpdateSettingCommand,
)
from src.dependencies import get_admin_setting_repository

router = APIRouter()
logger = logging.getLogger(__name__)


class UpdateSettingRequest(BaseModel):
    key: str
    value: str


@router.get("/settings")
async def get_settings(
    setting_repo=Depends(get_admin_setting_repository),
    admin_id: str = Depends(get_current_admin_user),
):
    use_case = GetSettingsUseCase(setting_repo)
    result = await use_case.execute()

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    settings_dict = result.ok_value.settings

    return ApiResponse(
        message="Settings retrieved",
        status=status.HTTP_200_OK,
        data=settings_dict,
    )


@router.put("/settings")
async def update_setting(
    request: UpdateSettingRequest,
    setting_repo=Depends(get_admin_setting_repository),
    admin_id: str = Depends(get_current_admin_user),
):
    command = UpdateSettingCommand(
        key=request.key, value=request.value, admin_id=admin_id
    )
    use_case = UpdateSettingUseCase(setting_repo)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    await record_admin_action(
        admin_id=admin_id,
        action="setting.update",
        target_type="setting",
        target_id=request.key,
        details={"key": request.key},
    )

    return ApiResponse(
        message="Setting updated",
        status=status.HTTP_200_OK,
    )


@router.get("/settings/{key}")
async def get_setting(
    key: str,
    setting_repo=Depends(get_admin_setting_repository),
    admin_id: str = Depends(get_current_admin_user),
):
    setting = await setting_repo.get(key)
    val = setting.value if setting else None

    return ApiResponse(
        message="Setting retrieved",
        status=status.HTTP_200_OK,
        data={"key": key, "value": val},
    )
