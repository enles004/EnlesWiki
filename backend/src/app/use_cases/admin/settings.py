import logging
from dataclasses import dataclass
from datetime import datetime

from libs.result import Error, Result, Return
from src.app.repositories.admin_setting_repository import AdminSettingRepository
from src.domain.admin_setting import AdminSetting

logger = logging.getLogger(__name__)


@dataclass
class GetSettingsResult:
    settings: dict[str, str]


class GetSettingsUseCase:
    def __init__(self, setting_repository: AdminSettingRepository):
        self.setting_repository = setting_repository

    async def execute(self) -> Result[GetSettingsResult, Error]:
        try:
            settings = await self.setting_repository.get_all()
            return Return.ok(
                GetSettingsResult(settings={s.key: s.value for s in settings})
            )
        except Exception as e:
            logger.error(f"Failed to get settings: {e}", exc_info=True)
            return Return.err(Error(code="get_settings_failed", message=str(e)))


@dataclass
class UpdateSettingCommand:
    key: str
    value: str
    admin_id: str


class UpdateSettingUseCase:
    def __init__(self, setting_repository: AdminSettingRepository):
        self.setting_repository = setting_repository

    async def execute(self, command: UpdateSettingCommand) -> Result[AdminSetting, Error]:
        try:
            setting = AdminSetting(
                key=command.key,
                value=command.value,
                updated_by=command.admin_id,
            )
            result = await self.setting_repository.set(setting)
            return Return.ok(result)
        except Exception as e:
            logger.error(f"Failed to update setting: {e}", exc_info=True)
            return Return.err(Error(code="update_setting_failed", message=str(e)))
