from typing import List

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from libs.datetime import get_now
from libs.result import Error, Return, Result
from src.domain.sql_models import GithubRepo


class GithubRepoRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_user_github_id(
        self, user_github_id: str
    ) -> Result[List[GithubRepo], Error]:
        try:
            result = await self.session.execute(
                select(GithubRepo).where(GithubRepo.user_github_id == user_github_id)
            )
            data = result.scalars().all()
            return Return.ok(list(data))
        except Exception as e:
            return Return.err(
                Error(
                    code="find_github_repos_error",
                    message="Failed to find GitHub repos",
                    reason=str(e),
                )
            )

    async def upsert_repos(
        self, user_github_id: str, repos: List[dict]
    ) -> Result[int, Error]:
        try:
            if not repos:
                return Return.ok(0)

            values = []
            for repo in repos:
                values.append(
                    {
                        "user_github_id": user_github_id,
                        "github_repo_id": repo.get("id"),
                        "name": repo.get("name", ""),
                        "full_name": repo.get("full_name", ""),
                        "description": repo.get("description"),
                        "html_url": repo.get("html_url", ""),
                        "clone_url": repo.get("clone_url", ""),
                        "default_branch": repo.get("default_branch", "main"),
                        "private": repo.get("private", False),
                        "language": repo.get("language"),
                        "stargazers_count": repo.get("stargazers_count", 0),
                        "updated_at": get_now(),
                    }
                )

            stmt = insert(GithubRepo).values(values)
            stmt = stmt.on_conflict_do_update(
                index_elements=["user_github_id", "github_repo_id"],
                set_={
                    "name": stmt.excluded.name,
                    "full_name": stmt.excluded.full_name,
                    "description": stmt.excluded.description,
                    "html_url": stmt.excluded.html_url,
                    "clone_url": stmt.excluded.clone_url,
                    "default_branch": stmt.excluded.default_branch,
                    "private": stmt.excluded.private,
                    "language": stmt.excluded.language,
                    "stargazers_count": stmt.excluded.stargazers_count,
                    "updated_at": stmt.excluded.updated_at,
                },
            )
            await self.session.execute(stmt)
            await self.session.flush()
            return Return.ok(len(repos))
        except Exception as e:
            return Return.err(
                Error(
                    code="upsert_github_repos_error",
                    message="Failed to upsert GitHub repos",
                    reason=str(e),
                )
            )

    async def delete_by_user_github_id(self, user_github_id: str) -> Result[int, Error]:
        try:
            result = await self.session.execute(
                delete(GithubRepo).where(GithubRepo.user_github_id == user_github_id)
            )
            await self.session.flush()
            return Return.ok(result.rowcount)
        except Exception as e:
            return Return.err(
                Error(
                    code="delete_github_repos_error",
                    message="Failed to delete GitHub repos",
                    reason=str(e),
                )
            )
