import sys
import os
import json
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock
from src.adapters.enles_wiki.services.content_hash_service import ContentHashService


class TestContentHashCompute:
    def setup_method(self):
        self.neo4j = MagicMock()
        self.redis = MagicMock()
        self.neo4j.query = AsyncMock()
        self.redis.get = AsyncMock(return_value=None)
        self.redis.set = AsyncMock()
        self.service = ContentHashService(
            neo4j_storage=self.neo4j, redis_service=self.redis
        )

    @pytest.mark.anyio
    async def test_compute_hash_returns_node_types_and_edge_count(self):
        self.neo4j.query.side_effect = [
            [
                {"type": "Class", "cnt": 10},
                {"type": "Function", "cnt": 50},
            ],
            [{"cnt": 30}],
        ]
        result = await self.service.compute_hash("repo-1")
        assert result["node_types"]["Class"] == 10
        assert result["node_types"]["Function"] == 50
        assert result["edge_count"] == 30
        assert "computed_at" in result

    @pytest.mark.anyio
    async def test_compute_hash_handles_empty_neo4j(self):
        self.neo4j.query.side_effect = [
            [],
            [{"cnt": 0}],
        ]
        result = await self.service.compute_hash("repo-1")
        assert result["node_types"] == {}
        assert result["edge_count"] == 0


class TestContentHashSkip:
    def setup_method(self):
        self.neo4j = MagicMock()
        self.redis = MagicMock()
        self.neo4j.query = AsyncMock()
        self.redis.set = AsyncMock()
        self.service = ContentHashService(
            neo4j_storage=self.neo4j, redis_service=self.redis
        )

    @pytest.mark.anyio
    async def test_should_skip_returns_true_when_hash_matches(self):
        cached = json.dumps(
            {"node_types": {"Class": 10}, "edge_count": 30, "computed_at": "..."}
        ).encode()
        self.redis.get = AsyncMock(return_value=cached)
        self.neo4j.query.side_effect = [
            [{"type": "Class", "cnt": 10}],
            [{"cnt": 30}],
        ]
        assert await self.service.should_skip("repo-1") is True

    @pytest.mark.anyio
    async def test_should_skip_returns_false_when_no_cache(self):
        self.redis.get = AsyncMock(return_value=None)
        self.neo4j.query.side_effect = [
            [{"type": "Class", "cnt": 10}],
            [{"cnt": 30}],
        ]
        assert await self.service.should_skip("repo-1") is False

    @pytest.mark.anyio
    async def test_should_skip_returns_false_when_hash_differs(self):
        cached = json.dumps(
            {"node_types": {"Class": 5}, "edge_count": 10, "computed_at": "..."}
        ).encode()
        self.redis.get = AsyncMock(return_value=cached)
        self.neo4j.query.side_effect = [
            [{"type": "Class", "cnt": 10}],
            [{"cnt": 30}],
        ]
        assert await self.service.should_skip("repo-1") is False


class TestContentHashSave:
    def setup_method(self):
        self.neo4j = MagicMock()
        self.redis = MagicMock()
        self.redis.set = AsyncMock()
        self.service = ContentHashService(
            neo4j_storage=self.neo4j, redis_service=self.redis
        )

    @pytest.mark.anyio
    async def test_save_hash_stores_to_redis(self):
        await self.service.save_hash(
            "repo-1", {"node_types": {}, "edge_count": 0, "computed_at": "now"}
        )
        self.redis.set.assert_called_once()
        args = self.redis.set.call_args
        assert args[0][0] == "wiki_hash:repo-1"
        assert args[1].get("expire_seconds") == 2592000
