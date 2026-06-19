import logging
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.services.unit_of_work import UnitOfWork
from sqlalchemy import select, func, desc, nulls_last
from src.domain.sql_models import UserGithub, User, GithubRepo

logger = logging.getLogger(__name__)


@dataclass
class ListGitHubConnectionsResult:
    connections: list[dict]
    total: int


class ListGitHubConnectionsUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self) -> Result[ListGitHubConnectionsResult, Error]:
        try:
            async with self.unit_of_work as uow:
                stmt = (
                    select(
                        UserGithub.id,
                        UserGithub.user_id,
                        UserGithub.github_username,
                        UserGithub.github_email,
                        UserGithub.repos_synced_at,
                        User.username,
                        func.count(GithubRepo.id).label("repo_count")
                    )
                    .outerjoin(User, User.id == UserGithub.user_id)
                    .outerjoin(GithubRepo, GithubRepo.user_github_id == UserGithub.id)
                    .group_by(
                        UserGithub.id,
                        UserGithub.user_id,
                        UserGithub.github_username,
                        UserGithub.github_email,
                        UserGithub.repos_synced_at,
                        User.username
                    )
                    .order_by(nulls_last(desc(UserGithub.repos_synced_at)))
                )
                result = await uow.session.execute(stmt)
                rows = result.fetchall()

                count_stmt = select(func.count(UserGithub.id))
                count_result = await uow.session.execute(count_stmt)
                total = count_result.scalar() or 0

                connections = [dict(row._mapping) for row in rows]
                return Return.ok(ListGitHubConnectionsResult(connections=connections, total=total))
        except Exception as e:
            logger.error(f"Failed to list GitHub connections: {e}", exc_info=True)
            return Return.err(Error(code="list_github_connections_failed", message=str(e)))
