import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock

from src.domain.feedback_models import FeedbackRecord
from src.adapters.repositories.mongo_feedback_repository import MongoFeedbackRepository


def _make_mock_db(find_one_return=None, find_cursor=None):
    db = MagicMock()
    collection = MagicMock()
    db.__getitem__ = MagicMock(return_value=collection)
    collection.insert_one = AsyncMock()
    collection.replace_one = AsyncMock()
    collection.find_one = AsyncMock(return_value=find_one_return)
    if find_cursor is not None:
        collection.find = MagicMock(return_value=find_cursor)
    repo = MongoFeedbackRepository(db)
    return repo, collection


def test_add_calls_insert_one():
    repo, collection = _make_mock_db()
    record = FeedbackRecord(id="test-1", query="q")
    import asyncio

    asyncio.run(repo.add(record))
    collection.insert_one.assert_called_once()


def test_get_returns_record_when_found():
    raw = {"id": "r1", "query": "q", "answer": "a", "_id": "mongoid"}
    repo, _ = _make_mock_db(find_one_return=raw)
    import asyncio

    result = asyncio.run(repo.get("r1"))
    assert result is not None
    assert result.id == "r1"
    assert result.query == "q"


def test_get_returns_none_when_not_found():
    repo, _ = _make_mock_db(find_one_return=None)
    import asyncio

    result = asyncio.run(repo.get("missing"))
    assert result is None


def test_update_calls_replace_one():
    repo, collection = _make_mock_db()
    record = FeedbackRecord(id="test-1", query="q")
    import asyncio

    asyncio.run(repo.update(record))
    collection.replace_one.assert_called_once()


def test_get_pending_corrections():
    class FakeCursor:
        def __init__(self, docs):
            self._docs = docs

        def limit(self, n):
            return self

        async def __aiter__(self):
            for d in self._docs:
                yield d

    docs = [
        {"id": f"fb-{i}", "needs_correction": True, "correction_status": "pending"}
        for i in range(3)
    ]
    cursor = FakeCursor(docs)
    repo, _ = _make_mock_db(find_cursor=cursor)
    import asyncio

    results = asyncio.run(repo.get_pending_corrections(limit=10))
    assert len(results) == 3
