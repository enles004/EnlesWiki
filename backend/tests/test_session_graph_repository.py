import pytest
from unittest.mock import AsyncMock, MagicMock
from src.adapters.repositories.mongo_session_graph_repository import (
    MongoSessionGraphRepository,
)


@pytest.fixture
def mock_collection():
    col = AsyncMock()
    db = MagicMock()
    db.__getitem__ = MagicMock(return_value=col)
    return col, db


@pytest.mark.asyncio
async def test_upsert_graph_inserts_new_document(mock_collection):
    col, db = mock_collection
    col.find_one = AsyncMock(return_value=None)

    repo = MongoSessionGraphRepository(db=db)
    nodes = [
        {
            "id": "n1",
            "label": "Foo",
            "type": "function",
            "file_path": "a.py",
            "start_line": 1,
        }
    ]
    edges = [{"source": "n1", "target": "n2", "type": "CALLS"}]

    await repo.upsert_graph(session_id="sess1", nodes=nodes, edges=edges)

    col.insert_one.assert_called_once()
    doc = col.insert_one.call_args[0][0]
    assert doc["session_id"] == "sess1"
    assert "n1" in doc["nodes"]
    assert "n1_n2_CALLS" in doc["edges"]


@pytest.mark.asyncio
async def test_upsert_graph_merges_into_existing(mock_collection):
    col, db = mock_collection
    existing_nodes = {
        "n1": {
            "id": "n1",
            "label": "Foo",
            "type": "function",
            "file_path": "a.py",
            "start_line": 1,
        }
    }
    existing_edges = {"n1_n2_CALLS": {"source": "n1", "target": "n2", "type": "CALLS"}}
    col.find_one = AsyncMock(
        return_value={
            "session_id": "sess1",
            "nodes": existing_nodes,
            "edges": existing_edges,
        }
    )

    repo = MongoSessionGraphRepository(db=db)
    new_nodes = [
        {
            "id": "n2",
            "label": "Bar",
            "type": "class",
            "file_path": "b.py",
            "start_line": 10,
        }
    ]
    new_edges = [{"source": "n2", "target": "n3", "type": "IMPORTS"}]

    await repo.upsert_graph(session_id="sess1", nodes=new_nodes, edges=new_edges)

    col.update_one.assert_called_once()
    update_doc = col.update_one.call_args[0][1]["$set"]
    assert "nodes.n2" in update_doc
    assert "edges.n2_n3_IMPORTS" in update_doc
    assert update_doc["nodes.n2"]["id"] == "n2"


@pytest.mark.asyncio
async def test_upsert_graph_overwrites_duplicate_node(mock_collection):
    col, db = mock_collection
    existing_nodes = {
        "n1": {
            "id": "n1",
            "label": "Old",
            "type": "function",
            "file_path": "a.py",
            "start_line": 1,
        }
    }
    col.find_one = AsyncMock(
        return_value={"session_id": "sess1", "nodes": existing_nodes, "edges": {}}
    )

    repo = MongoSessionGraphRepository(db=db)
    nodes = [
        {
            "id": "n1",
            "label": "New",
            "type": "class",
            "file_path": "b.py",
            "start_line": 5,
        }
    ]

    await repo.upsert_graph(session_id="sess1", nodes=nodes, edges=[])

    update_doc = col.update_one.call_args[0][1]["$set"]
    assert update_doc["nodes.n1"]["label"] == "New"


@pytest.mark.asyncio
async def test_get_graph_returns_lists(mock_collection):
    col, db = mock_collection
    col.find_one = AsyncMock(
        return_value={
            "session_id": "sess1",
            "nodes": {
                "n1": {
                    "id": "n1",
                    "label": "Foo",
                    "type": "function",
                    "file_path": "a.py",
                    "start_line": 1,
                }
            },
            "edges": {"n1_n2_CALLS": {"source": "n1", "target": "n2", "type": "CALLS"}},
        }
    )

    repo = MongoSessionGraphRepository(db=db)
    result = await repo.get_graph(session_id="sess1")

    assert len(result["nodes"]) == 1
    assert result["nodes"][0]["id"] == "n1"
    assert len(result["edges"]) == 1
    assert result["edges"][0]["source"] == "n1"


@pytest.mark.asyncio
async def test_get_graph_returns_empty_for_missing(mock_collection):
    col, db = mock_collection
    col.find_one = AsyncMock(return_value=None)

    repo = MongoSessionGraphRepository(db=db)
    result = await repo.get_graph(session_id="nonexistent")

    assert result["nodes"] == []
    assert result["edges"] == []
