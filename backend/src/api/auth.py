from fastapi import HTTPException, status, Request, Depends
from src.app.services.unit_of_work import UnitOfWork
from src.dependencies import get_auth_service, get_unit_of_work
from src.adapters.services.auth_service import AuthService
from src.domain.models import Role
from src.domain.sql_models import Repo


async def get_current_jwt_payload(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
) -> dict:
    authorization = request.cookies.get("token")

    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
        )

    payload = await auth_service.decode_token(authorization)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    return payload


async def get_current_user_id(payload: dict = Depends(get_current_jwt_payload)) -> str:
    return payload.get("sub")


async def get_user_with_repo_access(
    repo_id: str,
    user_id: str = Depends(get_current_user_id),
    uow: UnitOfWork = Depends(get_unit_of_work),
) -> str:
    async with uow:
        user_github_result = await uow.user_github_repository.find_by_user_id(user_id)
        if user_github_result.is_err() or not user_github_result.ok_value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User GitHub account not found",
            )

        user_github = user_github_result.ok_value
        repo = await uow.repo_repository.get_by_id(repo_id, user_github.id)

        if not repo:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this repository",
            )

    return user_id


import logging

logger = logging.getLogger(__name__)

async def get_current_admin_user(
    payload: dict = Depends(get_current_jwt_payload),
) -> str:
    role = payload.get("role")
    logger.info(f"Checking Admin Access. Payload: {payload}, Role: {role}")
    
    # Ensure robust string comparison
    if str(role) != str(Role.ADMIN.value):
        logger.warning(f"Access denied. Expected: {Role.ADMIN.value}, Got: {role}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return payload.get("sub")
