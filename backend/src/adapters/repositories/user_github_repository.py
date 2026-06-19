from typing import List

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from libs.result import Error, Return, Result
from src.domain.sql_models import UserGithub


class UserGithubRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_user_id(self, user_id: str) -> Result[UserGithub, Error]:
        try:
            result = await self.session.execute(
                select(UserGithub).where(UserGithub.user_id == user_id)
            )
            data = result.scalar_one_or_none()
            return Return.ok(data)
        except Exception as e:
            return Return.err(
                Error(
                    code="find_user_by_id_database_error",
                    message="An error occurred while accessing the database",
                    reason=str(e),
                )
            )

    async def find_by_github_username(
        self, github_username: str
    ) -> Result[UserGithub, Error]:
        try:
            result = await self.session.execute(
                select(UserGithub).where(UserGithub.github_username == github_username)
            )
            data = result.scalar_one_or_none()
            return Return.ok(data)
        except Exception as e:
            return Return.err(
                Error(
                    code="find_user_by_github_username_database_error",
                    message="An error occurred while accessing the database",
                    reason=str(e),
                )
            )

    async def find_by_id(self, github_id: str) -> Result[UserGithub | None, Error]:
        try:
            result = await self.session.execute(
                select(UserGithub).where(UserGithub.id == github_id)
            )
            data = result.scalar_one_or_none()
            return Return.ok(data)
        except Exception as e:
            return Return.err(
                Error(
                    code="find_user_github_by_id_error",
                    message="An error occurred while accessing the database",
                    reason=str(e),
                )
            )

    async def find_all(self) -> Result[List[UserGithub], Error]:
        try:
            result = await self.session.execute(select(UserGithub))
            data = result.scalars().all()
            return Return.ok(list(data))
        except Exception as e:
            return Return.err(
                Error(
                    code="find_all_user_github_error",
                    message="An error occurred while accessing the database",
                    reason=str(e),
                )
            )

    async def add(self, user_github: UserGithub) -> None:
        try:
            self.session.add(user_github)
            await self.session.flush()
        except Exception as e:
            raise e

    async def update(self, user_github: UserGithub) -> None:
        self.session.add(user_github)
        await self.session.flush()

    async def delete(self, user_github: UserGithub) -> None:
        await self.session.delete(user_github)
        await self.session.flush()
