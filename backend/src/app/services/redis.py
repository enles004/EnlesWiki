from abc import ABC, abstractmethod
from typing import Any, Optional


class Redis(ABC):

    @abstractmethod
    async def get(self, key: str) -> Optional[str]:
        pass

    @abstractmethod
    async def set(
        self, key: str, value: str, expire_seconds: Optional[int] = None, **kwargs: Any
    ) -> bool:
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        pass

    @abstractmethod
    async def expire(self, key: str, seconds: int) -> bool:
        pass

    @abstractmethod
    async def ttl(self, key: str) -> int:
        pass

    @abstractmethod
    async def incr(self, key: str, amount: int = 1) -> int:
        pass

    @abstractmethod
    async def decr(self, key: str) -> int:
        pass

    @abstractmethod
    async def hget(self, name: str, key: str) -> Optional[str]:
        pass

    @abstractmethod
    async def hset(self, name: str, key: str, value: str) -> bool:
        pass

    @abstractmethod
    async def srem(self, key: str, *values: str) -> int:
        pass

    @abstractmethod
    def pubsub(self) -> Any:
        pass

    @abstractmethod
    async def publish(self, channel: str, message: str) -> int:
        pass

    @abstractmethod
    async def rpush(self, key: str, value: str) -> int:
        pass

    @abstractmethod
    async def lpop(self, key: str) -> str | None:
        pass

    @abstractmethod
    async def llen(self, key: str) -> int:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass
