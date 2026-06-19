import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock

from src.domain.feedback_models import CorrectionRecord
from src.adapters.repositories.mongo_correction_repository import (
    MongoCorrectionRepository,
)


def _make_mock_db(find_one_return=None, find_cursor=None):
    db = MagicMock()
    collection = MagicMock()
    db.__getitem__ = MagicMock(return_value=collection)
    collection.insert_one = AsyncMock()
    collection.replace_one = AsyncMock()
    collection.update_one = AsyncMock()
    collection.find_one = AsyncMock(return_value=find_one_return)
    if find_cursor is not None:
        collection.find = MagicMock(return_value=find_cursor)
    repo = MongoCorrectionRepository(db)
    return repo, collection


def test_add_correction():
    repo, collection = _make_mock_db()
    record = CorrectionRecord(id="c1", original_query="q")
    import asyncio

    asyncio.run(repo.add(record))
    collection.insert_one.assert_called_once()


def test_get_correction():
    raw = {"id": "c1", "original_query": "q", "_id": "mongoid"}
    repo, _ = _make_mock_db(find_one_return=raw)
    import asyncio

    result = asyncio.run(repo.get("c1"))
    assert result is not None
    assert result.original_query == "q"


def test_increment_usage():
    repo, collection = _make_mock_db()
    import asyncio

    asyncio.run(repo.increment_usage("c1"))
    collection.update_one.assert_called_once()
    call_args = collection.update_one.call_args
    assert call_args[0][0] == {"id": "c1"}
    assert "$inc" in call_args[0][1]


def test_search_similar_returns_matching_corrections():
    class FakeCursor:
        def __init__(self, docs):
            self._docs = docs

        async def __aiter__(self):
            for d in self._docs:
                yield d

    embedding = [1.0, 0.0, 0.0]
    docs = [
        {
            "id": "c1",
            "query_embedding": [0.95, 0.0, 0.0],
            "confidence": 0.8,
            "original_query": "q1",
        },
        {
            "id": "c2",
            "query_embedding": [0.0, 1.0, 0.0],
            "confidence": 0.9,
            "original_query": "q2",
        },
        {
            "id": "c3",
            "query_embedding": [0.5, 0.5, 0.0],
            "confidence": 0.7,
            "original_query": "q3",
        },
    ]
    cursor = FakeCursor(docs)
    repo, _ = _make_mock_db(find_cursor=cursor)
    import asyncio

    results = asyncio.run(
        repo.search_similar(embedding, top_k=3, min_confidence=0.5, min_similarity=0.8)
    )
    assert len(results) == 1
    assert results[0].id == "c1"
