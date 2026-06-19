from sqlalchemy import select
from sqlalchemy.ext.asyncio.session import AsyncSession
from libs.result import Result, Error, Return
from src.domain.sql_models import User
from src.app.repositories.user_repository import (
    UserRepository as UserRepositoryInterface,
)


class UserRepository(UserRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def find_by_id(self, user_id: str) -> Result[User, Error]:
        try:
            result = await self.session.execute(select(User).where(User.id == user_id))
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

    async def create(self, user: User) -> None:
        self.session.add(user)

    async def update(self, user: User) -> None:
        self.session.add(user)

    async def delete(self, user: User) -> None:
        await self.session.delete(user)

    async def find_all_active(self) -> list[User]:
        """
        Find all active users.

        Returns:
            List of users whose account is active
        """
        result = await self.session.execute(select(User).where(User.active == True))
        return list(result.scalars().all())

    async def find_with_filters(
        self,
        page: int,
        page_size: int,
        search: str | None = None,
        status_account: bool | None = None,
        status_github_linked: bool | None = None,
    ) -> tuple[list[any], int]:
        from sqlalchemy import func, case, distinct
        from src.domain.sql_models import UserGithub, Repo

        # Base Query
        # We want: User, is_github_linked, repo_count
        stmt = (
            select(
                User,
                case((UserGithub.id != None, True), else_=False).label(
                    "is_github_linked"
                ),
                func.count(distinct(Repo.id)).label("repo_count"),
            )
            .outerjoin(UserGithub, User.id == UserGithub.user_id)
            .outerjoin(Repo, UserGithub.id == Repo.user_id)
            .group_by(User.id, UserGithub.id)
        )

        # Apply Filters
        if search:
            stmt = stmt.where(
                (User.username.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%"))
            )

        if status_account is not None:
            stmt = stmt.where(User.active == status_account)

        if status_github_linked is not None:
            if status_github_linked:
                stmt = stmt.where(UserGithub.id != None)
            else:
                stmt = stmt.where(UserGithub.id == None)

        # Count Total (Need separate query because of group_by)
        # Simplified count query: count of Users matching filters
        count_stmt = select(func.count(distinct(User.id))).outerjoin(
            UserGithub, User.id == UserGithub.user_id
        )

        if search:
            count_stmt = count_stmt.where(
                (User.username.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%"))
            )
        if status_account is not None:
            count_stmt = count_stmt.where(User.active == status_account)
        if status_github_linked is not None:
            if status_github_linked:
                count_stmt = count_stmt.where(UserGithub.id != None)
            else:
                count_stmt = count_stmt.where(UserGithub.id == None)

        total_res = await self.session.execute(count_stmt)
        total = total_res.scalar()

        # Pagination
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)

        result = await self.session.execute(stmt)
        rows = result.all()

        # Convert to list of objects/dicts expected by UseCase
        # UseCase expects UserListItem data structure
        from src.app.use_cases.admin.list_users import UserListItem

        items = []
        for row in rows:
            user = row[0]
            is_linked = row[1]
            r_count = row[2]

            items.append(
                UserListItem(
                    id=user.id,
                    username=user.username,
                    email=user.email,
                    active=user.active,
                    role=user.role,
                    created_at=str(user.created_at),
                    updated_at=str(user.updated_at),
                    is_github_linked=is_linked,
                    repo_count=r_count,
                )
            )

        return items, total
