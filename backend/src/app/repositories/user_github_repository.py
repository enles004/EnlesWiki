from abc import ABC, abstractmethod

from libs.result import Result, Error
from src.domain.sql_models import UserGithub


class UserGithubRepository(ABC):
    @abstractmethod
    async def find_by_user_id(self, user_id: str) -> Result[UserGithub, Error]:
        pass

    @abstractmethod
    async def find_by_github_username(
        self, github_username: str
    ) -> Result[UserGithub, Error]:
        pass

    @abstractmethod
    async def find_by_id(self, github_id: str) -> UserGithub | None:
        pass

    @abstractmethod
    async def add(self, user_github: UserGithub) -> None:
        pass

    @abstractmethod
    async def update(self, user_github: UserGithub) -> None:
        pass

    @abstractmethod
    async def delete(self, user_github: UserGithub) -> None:
        pass
