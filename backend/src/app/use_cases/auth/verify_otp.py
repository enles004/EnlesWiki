from dataclasses import dataclass
import logging
from typing import Dict, Any

from libs.result import Result, Err, Ok, Return, Error
from src.adapters.services.auth_service import AuthService
from src.adapters.services.redis_service import RedisService
from src.adapters.repositories.sql_unit_of_work import SQLAlchemyUnitOfWork
import hashlib

logger = logging.getLogger(__name__)


@dataclass
class VerifyOtpCommand:
    email: str
    otp: str


class VerifyOtpUseCase:
    def __init__(
        self,
        uow: SQLAlchemyUnitOfWork,
        auth_service: AuthService,
        redis_service: RedisService,
    ):
        self.uow = uow
        self.auth_service = auth_service
        self.redis_service = redis_service

    async def execute(self, command: VerifyOtpCommand) -> Result[Dict[str, Any], Error]:
        async with self.uow as uow:
            # Check OTP
            key = f"reset_otp:{command.email}"
            stored_otp_hash = await self.redis_service.get(key)

            # Hash input OTP
            input_otp_hash = hashlib.sha256(command.otp.encode()).hexdigest()

            if not stored_otp_hash or stored_otp_hash != input_otp_hash:
                return Return.err(
                    Error(
                        code="invalid_otp",
                        message="The provided OTP is invalid or has expired",
                    )
                )
            # Get User
            user_repo = uow.user_repository
            user = await user_repo.find_by_email(command.email)

            if not user:
                return Return.err(
                    Error(
                        code="user_not_found",
                        message="User not found",
                        reason="No user exists with the provided email",
                    )
                )

            # Generate Reset Token (5 minutes valid)
            token = await self.auth_service.create_token(
                user_id=str(user.id),
                email=user.email,
                type="reset_token",
                expires_delta=300,
            )

            # Delete OTP to prevent reuse
            await self.redis_service.delete(key)

            return Ok({"reset_token": token})
