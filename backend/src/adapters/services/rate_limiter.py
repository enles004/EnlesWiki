import logging
from dataclasses import dataclass

from src.app.services.redis import Redis

logger = logging.getLogger(__name__)


@dataclass
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after: int


class RedisRateLimiter:
    def __init__(self, redis: Redis):
        self._redis = redis

    async def check(
        self,
        key: str,
        max_requests: int,
        window_seconds: int,
    ) -> RateLimitResult:
        count = await self._redis.incr(key)
        if count == 1:
            await self._redis.expire(key, window_seconds)
        ttl = max(await self._redis.ttl(key), 0)
        return RateLimitResult(
            allowed=count <= max_requests,
            remaining=max(max_requests - count, 0),
            retry_after=ttl,
        )

    async def reset(self, key: str) -> None:
        await self._redis.delete(key)
