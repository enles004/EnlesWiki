from abc import ABC, abstractmethod
from typing import Any
from libs.result import Result, Error
from src.domain.sql_models import User


class UserRepository(ABC):
    @abstractmethod
    async def find_by_email(self, email: str) -> User | None:
        pass

    @abstractmethod
    async def find_by_id(self, user_id: str) -> Result[User, Error]:
        pass

    @abstractmethod
    async def create(self, user: User) -> None:
        pass

    @abstractmethod
    async def update(self, user: User) -> None:
        pass

    @abstractmethod
    async def find_with_filters(
        self,
        page: int,
        page_size: int,
        search: str | None = None,
        status_account: bool | None = None,
        status_github_linked: bool | None = None,
    ) -> tuple[list[Any], int]:
        pass

    @abstractmethod
    async def find_all_active(self) -> list[User]:
        pass

    @abstractmethod
    async def delete(self, user: User) -> None:
        pass
