from dataclasses import dataclass
import logging
import random

from libs.result import Result, Err, Ok, Return, Error
from src.adapters.services.mail_service import SMTPMailService
from src.adapters.repositories.sql_unit_of_work import SQLAlchemyUnitOfWork
from src.adapters.services.redis_service import RedisService
from src.adapters.services.workers.celery.task_queues.email_task_queue import (
    email_task_queue,
)

logger = logging.getLogger(__name__)


@dataclass
class ForgotPasswordCommand:
    email: str


import hashlib


class ForgotPasswordUseCase:
    def __init__(
        self,
        uow: SQLAlchemyUnitOfWork,
        mail_service: SMTPMailService,
        redis_service: RedisService,
    ):
        self.uow = uow
        self.mail_service = mail_service
        self.redis_service = redis_service

    async def execute(self, command: ForgotPasswordCommand) -> Result[bool, Error]:
        async with self.uow as uow:
            user_repo = uow.user_repository
            user = await user_repo.find_by_email(command.email)

            if not user:
                # We do not reveal if email exists, so we just return Ok
                logger.info(
                    f"Forgot password requested for non-existent email: {command.email}"
                )
                return Ok(True)

            # Generate OTP
            otp = f"{random.randint(0, 999999):06d}"
            logger.info(f"DEBUG OTP for {command.email}: {otp}")

            # Hash OTP
            otp_hash = hashlib.sha256(otp.encode()).hexdigest()

            # Store Hashed OTP in Redis with expiry (5 minutes)
            key = f"reset_otp:{command.email}"
            await self.redis_service.set(key, otp_hash, expire_seconds=300)

            try:
                email_task_queue.delay(
                    email=user.email, name=user.username or "User", otp=otp
                )
            except Exception as e:
                logger.error(f"Failed to enqueue OTP email task: {e}")
                return Return.err(
                    Error(code=str(e), message="Failed to send OTP email")
                )
            return Ok(True)
