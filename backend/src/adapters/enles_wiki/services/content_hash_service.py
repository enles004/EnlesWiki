import json
import logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


class ContentHashService:
    def __init__(self, neo4j_storage, redis_service):
        self._neo4j = neo4j_storage
        self._redis = redis_service

    async def compute_hash(self, repo_id: str) -> dict:
        try:
            stats = await self._neo4j.query(
                "MATCH (n {project_id: $pid}) "
                "RETURN labels(n)[0] as type, count(n) as cnt",
                {"pid": repo_id},
            )
        except Exception as exc:
            logger.warning("ContentHash Neo4j stats query failed: %s", exc)
            stats = []

        try:
            edge_result = await self._neo4j.query(
                "MATCH ()-[r {project_id: $pid}]->() RETURN count(r) as cnt",
                {"pid": repo_id},
            )
            edge_count = edge_result[0]["cnt"] if edge_result else 0
        except Exception as exc:
            logger.warning("ContentHash Neo4j edge query failed: %s", exc)
            edge_count = 0

        return {
            "node_types": {r["type"]: r["cnt"] for r in stats if r.get("type")},
            "edge_count": edge_count,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }

    async def should_skip(self, repo_id: str) -> bool:
        try:
            current = await self.compute_hash(repo_id)
            cached_raw = await self._redis.get(f"wiki_hash:{repo_id}")
            if not cached_raw:
                return False
            cached = json.loads(cached_raw)
            return (
                cached.get("node_types") == current["node_types"]
                and cached.get("edge_count") == current["edge_count"]
            )
        except Exception as exc:
            logger.warning("ContentHash should_skip failed: %s", exc)
            return False

    async def save_hash(self, repo_id: str, hash_data: dict) -> None:
        try:
            await self._redis.set(
                f"wiki_hash:{repo_id}",
                json.dumps(hash_data),
                expire_seconds=2592000,
            )
        except Exception as exc:
            logger.warning("ContentHash save_hash failed: %s", exc)
