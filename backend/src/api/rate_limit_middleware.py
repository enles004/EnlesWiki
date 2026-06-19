"""Centralized per-endpoint rate limiting.

Throttling used to be copy-pasted into individual route handlers; this
middleware keeps every throttled endpoint in one registry. It is a pure
ASGI middleware (not BaseHTTPMiddleware) so it cannot interfere with the
SSE streaming responses used by chat and the admin dashboard.
"""

import logging
from dataclasses import dataclass
from typing import Callable, Optional

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RateLimitRule:
    method: str
    path: str
    name: str
    max_requests: int
    window_seconds: int


# One registry for every throttled endpoint. Limits are per client IP —
# the middleware runs before auth, which is exactly where brute-force
# protection belongs.
RATE_LIMIT_RULES = [
    RateLimitRule("POST", "/api/auth/login", "auth:login", 5, 60),
    RateLimitRule("POST", "/api/auth/verify-otp", "auth:verify-otp", 10, 60),
    RateLimitRule("POST", "/api/auth/forgot-password", "auth:forgot-password", 3, 60),
    RateLimitRule("POST", "/api/chat/answer", "chat:answer", 30, 60),
]


def _default_limiter_factory():
    from src.dependencies import get_rate_limiter

    return get_rate_limiter()


class RateLimitMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        rules: Optional[list[RateLimitRule]] = None,
        limiter_factory: Callable = _default_limiter_factory,
    ):
        self.app = app
        self._rules = {(r.method, r.path): r for r in (rules or RATE_LIMIT_RULES)}
        self._limiter_factory = limiter_factory

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        rule = self._rules.get((scope["method"], scope["path"]))
        if rule is None:
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        ip = client[0] if client else "unknown"

        try:
            result = await self._limiter_factory().check(
                f"ratelimit:{rule.name}:{ip}",
                rule.max_requests,
                rule.window_seconds,
            )
        except Exception as e:
            # Fail open: a Redis hiccup must not lock everyone out.
            logger.warning(f"Rate limit check failed for {rule.name}: {e}")
            await self.app(scope, receive, send)
            return

        if not result.allowed:
            response = JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": 429,
                        "message": "Too many requests. Try again later.",
                    }
                },
                headers={"Retry-After": str(result.retry_after)},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)
