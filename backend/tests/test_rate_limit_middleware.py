import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock

from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from src.adapters.services.rate_limiter import RateLimitResult
from src.api.rate_limit_middleware import RateLimitMiddleware, RateLimitRule


def _make_app(limiter, rules=None):
    async def ok(request):
        return PlainTextResponse("ok")

    app = Starlette(
        routes=[
            Route("/api/auth/login", ok, methods=["POST"]),
            Route("/api/other", ok, methods=["POST"]),
        ]
    )
    return TestClient(
        RateLimitMiddleware(
            app,
            rules=rules
            or [RateLimitRule("POST", "/api/auth/login", "auth:login", 5, 60)],
            limiter_factory=lambda: limiter,
        ),
        raise_server_exceptions=True,
    )


def _limiter(allowed: bool, retry_after: int = 30):
    limiter = MagicMock()
    limiter.check = AsyncMock(
        return_value=RateLimitResult(allowed=allowed, remaining=0, retry_after=retry_after)
    )
    return limiter


def test_under_limit_passes_through():
    limiter = _limiter(allowed=True)
    client = _make_app(limiter)
    resp = client.post("/api/auth/login")
    assert resp.status_code == 200
    key = limiter.check.await_args.args[0]
    assert key.startswith("ratelimit:auth:login:")


def test_over_limit_returns_429_with_retry_after():
    limiter = _limiter(allowed=False, retry_after=42)
    client = _make_app(limiter)
    resp = client.post("/api/auth/login")
    assert resp.status_code == 429
    assert resp.headers["retry-after"] == "42"
    body = resp.json()
    assert body["error"]["code"] == 429


def test_unmatched_path_skips_limiter():
    limiter = _limiter(allowed=True)
    client = _make_app(limiter)
    resp = client.post("/api/other")
    assert resp.status_code == 200
    limiter.check.assert_not_awaited()


def test_redis_failure_fails_open():
    """A Redis hiccup must not lock every user out of login."""
    limiter = MagicMock()
    limiter.check = AsyncMock(side_effect=ConnectionError("redis down"))
    client = _make_app(limiter)
    resp = client.post("/api/auth/login")
    assert resp.status_code == 200
