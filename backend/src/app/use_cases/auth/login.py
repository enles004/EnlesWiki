import datetime
import logging
from dataclasses import dataclass
from typing import Dict, Any

from libs.result import Result, Error, Return
from src.adapters.services.auth_service import AuthService
from src.domain.models import Role

logger = logging.getLogger(__name__)


@dataclass
class LoginCommand:
    email: str
    password: str


@dataclass
class LoginResult:
    token: str
    refresh_token: str
    user: Dict[str, Any]


class LoginUseCase:
    def __init__(self, unit_of_work, auth_service: AuthService):
        self.unit_of_work = unit_of_work
        self.auth_service = auth_service

    async def execute(self, command: LoginCommand) -> Result:
        logger.info(f"Received LoginCommand: email='{command.email}'")
        async with self.unit_of_work as uow:

            logger.debug(f"Finding user by email: '{command.email}'")

            user = await uow.user_repository.find_by_email(command.email)

            if not user:
                logger.warning(
                    f"Login failed: User not found with email='{command.email}'"
                )
                return Return.err(
                    Error(
                        code="invalid_credentials",
                        message="Invalid email or password",
                        reason="User not found",
                    )
                )

            logger.debug(f"User found: id='{user.id}', email='{user.email}'")

            if not user.active:
                logger.warning(
                    f"Login failed: User account is inactive, id='{user.id}', email='{user.email}'"
                )
                return Return.err(
                    Error(
                        code="inactive_account",
                        message="Your account is inactive",
                        reason="User account is inactive",
                    )
                )

            # Verify password
            valid = await AuthService.verify_password(
                command.password, user.hashed_password
            )
            if not valid:
                logger.warning(
                    f"Login failed: Invalid password for user id='{user.id}', email='{user.email}'"
                )
                return Return.err(
                    Error(
                        code="invalid_credentials",
                        message="Invalid email or password",
                        reason="Invalid password",
                    )
                )

            # Generate JWT token
            logger.info(f"Generating JWT token for user '{user.id}'")
            expires_access = 7 * 24 * 60 * 60
            expires_refresh = 30 * 24 * 60 * 60

            user_role = user.role or Role.USER

            token = await self.auth_service.create_token(
                user_id=user.id,
                email=user.email,
                type="access_token",
                role=user_role,
                expires_delta=expires_access,
            )
            refresh_token = await self.auth_service.create_token(
                user_id=user.id,
                email=user.email,
                type="refresh_token",
                role=user_role,
                expires_delta=expires_refresh,
            )

            # Return success result
            return Return.ok(
                LoginResult(
                    token=token,
                    refresh_token=refresh_token,
                    user={
                        "id": str(user.id),
                        "email": user.email,
                        "username": user.username,
                        "role": user.role,
                        "active": user.active,
                        "created_at": user.created_at.isoformat(),
                        "updated_at": user.updated_at.isoformat(),
                    },
                )
            )
