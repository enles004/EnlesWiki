import hashlib
import json
import logging
from typing import Any, Optional

from src.app.services.cache_service import CacheService, CacheConfig

logger = logging.getLogger(__name__)


class QueryCache:
    def __init__(self, redis_service: CacheService, config: CacheConfig = None):
        self.redis = redis_service
        self.config = config or CacheConfig()
        self._hits = 0
        self._misses = 0

    def _hash_key(self, query: str, project_id: str) -> str:
        content = f"{project_id}:{query}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    async def get_embedding(
        self,
        query: str,
        project_id: str,
    ) -> Optional[list[float]]:
        key = f"emb:{self._hash_key(query, project_id)}"
        try:
            cached = await self.redis.get(key)
            if cached:
                self._hits += 1
                logger.debug(f"Cache HIT for embedding: {key}")
                return json.loads(cached)
            self._misses += 1
            return None
        except Exception as e:
            logger.warning(f"Cache get failed: {e}")
            return None

    async def set_embedding(
        self,
        query: str,
        project_id: str,
        embedding: list[float],
    ) -> bool:
        key = f"emb:{self._hash_key(query, project_id)}"
        try:
            value = json.dumps(embedding)
            await self.redis.set(
                key, value, ttl_seconds=self.config.embedding_ttl_seconds
            )
            logger.debug(f"Cache SET embedding: {key}")
            return True
        except Exception as e:
            logger.warning(f"Cache set failed: {e}")
            return False

    def get_stats(self) -> dict:
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": hit_rate,
        }


class ResultCache:
    def __init__(self, redis_service: CacheService, config: CacheConfig = None):
        self.redis = redis_service
        self.config = config or CacheConfig()
        self._hits = 0
        self._misses = 0

    def _hash_key(self, query: str, project_id: str, top_k: int) -> str:
        content = f"{project_id}:{top_k}:{query}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    async def get_results(
        self,
        query: str,
        project_id: str,
        top_k: int = 5,
    ) -> Optional[list[dict]]:
        key = f"res:{self._hash_key(query, project_id, top_k)}"
        try:
            cached = await self.redis.get(key)
            if cached:
                self._hits += 1
                logger.info(f"Result cache HIT: {key}")
                return json.loads(cached)
            self._misses += 1
            return None
        except Exception as e:
            logger.warning(f"Result cache get failed: {e}")
            return None

    async def set_results(
        self,
        query: str,
        project_id: str,
        top_k: int,
        results: list[dict],
    ) -> bool:
        key = f"res:{self._hash_key(query, project_id, top_k)}"
        try:
            value = json.dumps(results)
            await self.redis.set(
                key, value, ttl_seconds=self.config.result_ttl_seconds
            )
            logger.info(f"Result cache SET: {key} ({len(results)} items)")
            return True
        except Exception as e:
            logger.warning(f"Result cache set failed: {e}")
            return False

    async def invalidate_project(self, project_id: str) -> int:
        pattern = f"res:*{project_id[:8]}*"
        try:
            count = await self.redis.delete_pattern(pattern)
            logger.info(f"Invalidated {count} cached results for project {project_id}")
            return count
        except Exception as e:
            logger.warning(f"Cache invalidation failed: {e}")
            return 0

    def get_stats(self) -> dict:
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": hit_rate,
        }
