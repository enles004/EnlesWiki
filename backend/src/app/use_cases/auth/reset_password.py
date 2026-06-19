from dataclasses import dataclass
import logging
from libs.result import Result, Ok, Return, Error
from src.adapters.services.auth_service import AuthService
from src.adapters.repositories.sql_unit_of_work import SQLAlchemyUnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class ResetPasswordCommand:
    token: str
    new_password: str


class ResetPasswordUseCase:
    def __init__(
        self,
        uow: SQLAlchemyUnitOfWork,
        auth_service: AuthService,
    ):
        self.uow = uow
        self.auth_service = auth_service

    async def execute(self, command: ResetPasswordCommand) -> Result[bool, Error]:
        payload = await self.auth_service.decode_token(command.token)
        if not payload:
            return Return.err(
                Error(code="invalid_credentials", message="Invalid email or password")
            )

        if payload.get("type") != "reset_token":
            return Return.err(
                Error(
                    code="invalid_token",
                    message="Invalid token type",
                    reason="Token is not a reset token",
                )
            )

        user_id = payload.get("sub")

        async with self.uow as uow:
            user_repo = uow.user_repository
            result = await user_repo.find_by_id(user_id)
            if result.is_err():
                return Return.err(result.value)
            user = result.ok_value

            if not user:
                return Return.err(
                    Error(
                        code="user_not_found",
                        message="User not found",
                        reason="No user exists for the provided token",
                    )
                )

            # Update Password
            hashed = await self.auth_service.hash_password(command.new_password)
            user.hashed_password = hashed

            return Ok(True)
