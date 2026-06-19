import sys
import os
import asyncio
from unittest.mock import AsyncMock, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline


def _run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


def _make_pipeline():
    original_init = IngestionPipeline.__init__

    def mock_init(self, config):
        self._config = config
        self._graph_storage = AsyncMock()
        self._vector_storage = AsyncMock()

    IngestionPipeline.__init__ = mock_init
    pipeline = IngestionPipeline(MagicMock())
    IngestionPipeline.__init__ = original_init
    return pipeline


class TestBuildCallsRelationship:
    def test_calls_uses_resolved_parent_context(self):
        pipeline = _make_pipeline()
        pipeline._graph_storage.execute_write_query.return_value = [{"rel_count": 5}]
        _run_async(pipeline._build_calls("proj_123"))
        call_args = pipeline._graph_storage.execute_write_query.call_args
        cypher = call_args[0][0]
        params = call_args[0][1]
        assert "resolved_name" in cypher
        assert params["project_id"] == "proj_123"


class TestBuildExtendsRelationship:
    def test_extends_created(self):
        pipeline = _make_pipeline()
        pipeline._graph_storage.execute_write_query.return_value = [{"rel_count": 3}]
        _run_async(pipeline._build_extends("proj_123"))
        call_args = pipeline._graph_storage.execute_write_query.call_args
        cypher = call_args[0][0]
        assert "EXTENDS" in cypher
        assert "base_classes" in cypher


class TestBuildDefinedInRelationship:
    def test_file_nodes_created(self):
        pipeline = _make_pipeline()
        pipeline._graph_storage.query.return_value = [
            {"file_path": "src/main.py"},
            {"file_path": "src/utils.py"},
        ]
        pipeline._graph_storage.add_node.return_value = None
        pipeline._graph_storage.execute_write_query.return_value = []
        _run_async(pipeline._build_defined_in("proj_123"))
        assert pipeline._graph_storage.query.called


class TestBuildContainsRelationship:
    def test_contains_created(self):
        pipeline = _make_pipeline()
        pipeline._graph_storage.execute_write_query.return_value = [{"rel_count": 10}]
        _run_async(pipeline._build_contains("proj_123"))
        call_args = pipeline._graph_storage.execute_write_query.call_args
        cypher = call_args[0][0]
        assert "CONTAINS" in cypher
        assert "parent_context" in cypher


class TestBuildImportsRelationship:
    def test_imports_created(self):
        pipeline = _make_pipeline()
        pipeline._graph_storage.execute_write_query.return_value = [{"rel_count": 7}]
        _run_async(pipeline._build_imports("proj_123"))
        call_args = pipeline._graph_storage.execute_write_query.call_args
        cypher = call_args[0][0]
        assert "IMPORTS" in cypher
