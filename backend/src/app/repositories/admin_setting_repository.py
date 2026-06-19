from abc import ABC, abstractmethod

from src.domain.admin_setting import AdminSetting


class AdminSettingRepository(ABC):

    @abstractmethod
    async def get(self, key: str) -> AdminSetting | None:
        ...

    @abstractmethod
    async def set(self, setting: AdminSetting) -> AdminSetting:
        ...

    @abstractmethod
    async def get_all(self) -> list[AdminSetting]:
        ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        ...
