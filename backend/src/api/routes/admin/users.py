import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, status, HTTPException, Query
from pydantic import BaseModel, Field, EmailStr

from libs.result import is_err, is_ok
from src.api.error import ClientError, ServerError
from src.dependencies import get_unit_of_work, get_auth_service
from src.api.auth import get_current_admin_user
from src.api.routes.admin.audit_log import record_admin_action
from src.api.schemas.common import ApiResponse, ApiResponseWithMetadata
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import User

router = APIRouter()
logger = logging.getLogger(__name__)

# --- Schemas ---


class AdminUserResponse(BaseModel):
    id: str
    username: str
    email: str
    active: bool
    role: str
    created_at: str
    updated_at: str
    is_github_linked: bool
    repo_count: int


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    password: str = Field(min_length=6)
    role: str = Field(default="user", pattern="^(user|admin)$")


class UpdateUserStatusRequest(BaseModel):
    active: bool


@router.get("/users", response_model=ApiResponseWithMetadata[List[AdminUserResponse]])
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    status_account: Optional[bool] = Query(None),
    status_github_linked: Optional[bool] = Query(None),
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """
    List users with pagination, search, and filters.
    """
    from src.app.use_cases.admin.list_users import ListUsersUseCase, ListUsersCommand

    logger.info(
        f"List Users Request: page={page}, size={page_size}, search={search}, account={status_account}, github={status_github_linked}"
    )

    use_case = ListUsersUseCase(uow)
    command = ListUsersCommand(
        page=page,
        page_size=page_size,
        search=search,
        status_account=status_account,
        status_github_linked=status_github_linked,
    )

    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(result.err_value)

    res_data = result.ok_value

    # Map to response model
    data = [
        AdminUserResponse(
            id=u.id,
            username=u.username,
            email=u.email,
            active=u.active,
            role=u.role,
            created_at=u.created_at,
            updated_at=u.updated_at,
            is_github_linked=u.is_github_linked,
            repo_count=u.repo_count,
        )
        for u in res_data.data
    ]

    return {
        "message": "Users retrieved successfully",
        "status": status.HTTP_200_OK,
        "data": data,
        "metadata": {
            "page": res_data.page,
            "page_size": res_data.page_size,
            "total": res_data.total,
            "total_pages": res_data.total_pages,
        },
    }


@router.get("/users/{user_id}", response_model=ApiResponse[AdminUserResponse])
async def get_user_detail(
    user_id: str,
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    from src.app.use_cases.admin.get_user_detail import (
        GetUserDetailUseCase,
        GetUserDetailCommand,
    )

    use_case = GetUserDetailUseCase(uow)
    command = GetUserDetailCommand(user_id=user_id)

    result = await use_case.execute(command)

    if result.is_err():
        err = result.err_value
        if err.code == "user_not_found":
            raise ClientError(
                base_error=err,
                status_code=status.HTTP_404_NOT_FOUND,
            )
        raise ServerError(err)

    res = result.ok_value
    data = AdminUserResponse(
        id=res.id,
        username=res.username,
        email=res.email,
        active=res.active,
        role=res.role,
        created_at=res.created_at,
        updated_at=res.updated_at,
        is_github_linked=False,  # Standard response doesn't include it in detail yet
        repo_count=0,
    )

    return ApiResponse(
        message="User detail retrieved", status=status.HTTP_200_OK, data=data
    )


@router.post("/users", response_model=ApiResponse[AdminUserResponse])
async def create_user(
    body: CreateUserRequest,
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
    auth_service=Depends(get_auth_service),
):
    from src.app.use_cases.admin.create_user import CreateUserUseCase, CreateUserCommand

    use_case = CreateUserUseCase(uow, auth_service)
    command = CreateUserCommand(
        username=body.username, email=body.email, password=body.password, role=body.role
    )

    result = await use_case.execute(command)

    if result.is_err():
        err = result.err_value
        if err.code == "email_already_exists":
            raise ClientError(
                base_error=err,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        raise ServerError(err)

    res = result.ok_value
    data = AdminUserResponse(
        id=res.id,
        username=res.username,
        email=res.email,
        active=res.active,
        role=res.role,
        created_at=res.created_at,
        updated_at=res.updated_at,
        is_github_linked=False,
        repo_count=0,
    )

    await record_admin_action(
        admin_id=admin_id,
        action="user.create",
        target_type="user",
        target_id=res.id,
        details={"email": res.email, "role": res.role},
    )

    return ApiResponse(
        message="User created successfully",
        status=status.HTTP_201_CREATED,
        data=data,
    )


@router.put("/users/{user_id}/status", response_model=ApiResponse[AdminUserResponse])
async def toggle_user_status(
    user_id: str,
    body: UpdateUserStatusRequest,
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    from src.app.use_cases.admin.toggle_user_status import (
        ToggleUserStatusUseCase,
        ToggleUserStatusCommand,
    )

    use_case = ToggleUserStatusUseCase(uow)
    command = ToggleUserStatusCommand(user_id=user_id, active=body.active)

    result = await use_case.execute(command)

    if result.is_err():
        err = result.err_value
        if err.code == "user_not_found":
            raise ClientError(
                base_error=err,
                status_code=status.HTTP_404_NOT_FOUND,
            )
        raise ServerError(err)

    res = result.ok_value
    data = AdminUserResponse(
        id=res.id,
        username=res.username,
        email=res.email,
        active=res.active,
        role=res.role,
        created_at=res.created_at,
        updated_at=res.updated_at,
        is_github_linked=False,
        repo_count=0,
    )

    await record_admin_action(
        admin_id=admin_id,
        action="user.activate" if body.active else "user.block",
        target_type="user",
        target_id=user_id,
        details={"email": res.email},
    )

    return ApiResponse(
        message=f"User {'activated' if body.active else 'blocked'} successfully",
        status=status.HTTP_200_OK,
        data=data,
    )


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    from src.app.use_cases.admin.delete_user import DeleteUserUseCase, DeleteUserCommand

    use_case = DeleteUserUseCase(uow)
    command = DeleteUserCommand(user_id=user_id)

    result = await use_case.execute(command)

    if result.is_err():
        err = result.err_value
        if err.code == "user_not_found":
            raise ClientError(
                base_error=err,
                status_code=status.HTTP_404_NOT_FOUND,
            )
        raise ServerError(err)

    await record_admin_action(
        admin_id=admin_id,
        action="user.delete",
        target_type="user",
        target_id=user_id,
    )

    return None
