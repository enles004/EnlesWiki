import math
from dataclasses import dataclass
from typing import List, Optional, Any

from libs.result import Result, Return
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import User


@dataclass
class ListUsersCommand:
    page: int = 1
    page_size: int = 10
    search: Optional[str] = None
    status_account: Optional[bool] = None  # True/False for active/inactive
    status_github_linked: Optional[bool] = None  # True/False for linked/not linked


@dataclass
class UserListItem:
    id: str
    username: str
    email: str
    active: bool
    role: str
    created_at: str
    updated_at: str
    is_github_linked: bool
    repo_count: int


@dataclass
class ListUsersResult:
    data: List[UserListItem]
    total: int
    total_pages: int
    page: int
    page_size: int


class ListUsersUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ListUsersCommand) -> Result[ListUsersResult, Any]:
        async with self.unit_of_work as uow:
            # We will use the repository to fetch data with complex filters
            # So we need to add a method to UserRepository
            # For now, let's assume the method exists: find_with_filters
            
            users_data, total = await uow.user_repository.find_with_filters(
                page=command.page,
                page_size=command.page_size,
                search=command.search,
                status_account=command.status_account,
                status_github_linked=command.status_github_linked,
            )

            total_pages = math.ceil(total / command.page_size)

            return Return.ok(
                ListUsersResult(
                    data=users_data,
                    total=total,
                    total_pages=total_pages,
                    page=command.page,
                    page_size=command.page_size,
                )
            )
