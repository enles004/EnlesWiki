import logging
from typing import Optional, Any

import redis.asyncio as redis

from src.app.services.redis import Redis

logger = logging.getLogger(__name__)


class RedisService(Redis):
    def __init__(self, url: str):
        self._url = url
        self._client: Optional[redis.Redis] = None

    def _get_client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.from_url(self._url, decode_responses=True)
        return self._client

    @property
    def client(self) -> redis.Redis:
        return self._get_client()

    async def get(self, key: str) -> Optional[str]:
        client = self._get_client()
        return await client.get(key)

    async def set(
        self, key: str, value: str, expire_seconds: Optional[int] = None, **kwargs: Any
    ) -> bool:
        client = self._get_client()
        result = await client.set(key, value, ex=expire_seconds, **kwargs)
        return result is True or result == "OK"

    async def delete(self, key: str) -> bool:
        client = self._get_client()
        result = await client.delete(key)
        return result > 0

    async def exists(self, key: str) -> bool:
        client = self._get_client()
        result = await client.exists(key)
        return result > 0

    async def expire(self, key: str, seconds: int) -> bool:
        client = self._get_client()
        return await client.expire(key, seconds)

    async def ttl(self, key: str) -> int:
        client = self._get_client()
        return await client.ttl(key)

    async def incr(self, key: str, amount: int = 1) -> int:
        client = self._get_client()
        return await client.incr(key, amount)

    async def decr(self, key: str) -> int:
        client = self._get_client()
        return await client.decr(key)

    async def hget(self, name: str, key: str) -> Optional[str]:
        client = self._get_client()
        return await client.hget(name, key)

    async def hset(self, name: str, key: str, value: str) -> bool:
        client = self._get_client()
        result = await client.hset(name, key, value)
        return result >= 0

    async def hgetall(self, name: str) -> dict[str, str]:
        client = self._get_client()
        return await client.hgetall(name)

    async def srem(self, key: str, *values: str) -> int:
        client = self._get_client()
        return await client.srem(key, *values)

    async def publish(self, channel: str, message: str) -> int:
        client = self._get_client()
        return await client.publish(channel, message)

    async def rpush(self, key: str, value: str) -> int:
        client = self._get_client()
        return await client.rpush(key, value)

    async def lpop(self, key: str) -> str | None:
        client = self._get_client()
        return await client.lpop(key)

    async def llen(self, key: str) -> int:
        client = self._get_client()
        return await client.llen(key)

    def pubsub(self) -> Any:
        client = self._get_client()
        return client.pubsub()

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None
            logger.info("Redis connection closed")
