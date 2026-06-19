import logging
from dataclasses import dataclass

from libs.result import Result, Return, Error
from src.adapters.services.auth_service import AuthService
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class RefreshTokenCommand:
    refresh_token: str


@dataclass
class RefreshTokenResult:
    token: str
    refresh_token: str


class RefreshTokenUseCase:
    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service

    async def execute(self, command: RefreshTokenCommand) -> Result:
        logger.info(f"Received RefreshTokenCommand")
        if not command.refresh_token:
            logger.warning("No refresh token provided in command")
            return Return.err(
                Error(
                    code="invalid_token",
                    message="No refresh token provided",
                    reason="Empty token",
                )
            )

        payload = await self.auth_service.decode_token(command.refresh_token)

        if not payload:
            logger.warning("Failed to decode refresh token")
            return Return.err(
                Error(
                    code="invalid_token",
                    message="Invalid token",
                    reason="Token decode failed",
                )
            )

        if payload.get("type") != "refresh_token":
            logger.warning(f"Invalid token type for refresh: {payload.get('type')}")
            return Return.err(
                Error(
                    code="invalid_token",
                    message="Invalid token type",
                    reason="Expected refresh_token type",
                )
            )

        logger.info(f"Generating JWT token for user '{payload.get('sub')}'")
        expires_access = 7 * 24 * 60 * 60
        expires_refresh = 30 * 24 * 60 * 60

        token = await self.auth_service.create_token(
            user_id=payload.get("sub"),
            email=payload.get("email"),
            type="access_token",
            expires_delta=expires_access,
        )
        refresh_token = await self.auth_service.create_token(
            user_id=payload.get("sub"),
            email=payload.get("email"),
            type="refresh_token",
            expires_delta=expires_refresh,
        )

        # Return success result
        return Return.ok(
            RefreshTokenResult(
                token=token,
                refresh_token=refresh_token,
            )
        )
