import logging
from datetime import datetime, timedelta
from datetime import timezone
from typing import Dict, Any, Optional

import bcrypt
import jwt

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self, jwt_secret: str, jwt_algorithm: str, jwt_expiration_minutes: int
    ):
        self.jwt_secret = jwt_secret
        self.jwt_algorithm = jwt_algorithm
        self.jwt_expiration_minutes = jwt_expiration_minutes

    @staticmethod
    async def verify_password(plain_password: str, hashed_password: str) -> bool:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )

    @staticmethod
    async def hash_password(password: str) -> str:
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    async def create_token(
        self,
        user_id: str,
        email: str,
        type: str,
        role: Optional[str] = None,
        expires_delta: int = None,
    ) -> str:
        if expires_delta:
            expire = datetime.now(timezone.utc) + timedelta(seconds=expires_delta)
        else:
            expire = datetime.now(timezone.utc) + timedelta(
                minutes=self.jwt_expiration_minutes
            )

        logger.debug(f"Creating token for user {user_id}")

        payload = {
            "sub": str(user_id),
            "email": str(email),
            "type": type,
            "exp": expire,
        }

        if role:
            payload["role"] = role

        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)

    async def decode_token(self, token: str) -> Dict[str, Any]:
        try:
            payload = jwt.decode(
                token, self.jwt_secret, algorithms=[self.jwt_algorithm]
            )

            logger.debug(
                f"Token decoded successfully. Payload keys: {list(payload.keys())}"
            )

            return payload
        except jwt.PyJWTError as e:
            logger.error(f"JWT error while decoding token: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error while decoding token: {str(e)}")
            return None
