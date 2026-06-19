from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.repositories.admin_setting_repository import AdminSettingRepository
from src.domain.admin_setting import AdminSetting


class SQLAdminSettingRepository(AdminSettingRepository):

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, key: str) -> AdminSetting | None:
        result = await self.session.execute(
            select(AdminSetting).where(AdminSetting.key == key)
        )
        return result.scalar_one_or_none()

    async def set(self, setting: AdminSetting) -> AdminSetting:
        existing = await self.get(setting.key)
        if existing:
            existing.value = setting.value
            existing.updated_at = setting.updated_at
            existing.updated_by = setting.updated_by
            self.session.add(existing)
            await self.session.flush()
            await self.session.refresh(existing)
            return existing
        self.session.add(setting)
        await self.session.flush()
        await self.session.refresh(setting)
        return setting

    async def get_all(self) -> list[AdminSetting]:
        result = await self.session.execute(select(AdminSetting))
        return list(result.scalars().all())

    async def delete(self, key: str) -> None:
        await self.session.execute(
            delete(AdminSetting).where(AdminSetting.key == key)
        )
