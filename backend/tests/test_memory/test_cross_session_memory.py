"""Tests for Phase B: Cross-Session Memory."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from src.adapters.enles_wiki.services.memory_service import MongoMemoryService
from src.domain.chat_models import ChatMessage, ChatSession
from libs.result import Return


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    repo.get_session.return_value = ChatSession(
        id="s1", user_id="u1", repo_id="r1", summary="test summary",
    )
    repo.get_messages_by_session.return_value = [
        ChatMessage(id="m1", session_id="s1", role="user", content="hello"),
    ]
    return repo


@pytest.fixture
def mock_vector_storage():
    storage = AsyncMock()
    storage.search.return_value = []
    return storage


@pytest.fixture
def memory_service(mock_repo, mock_vector_storage):
    return MongoMemoryService(
        chat_history_repo=mock_repo,
        generator=AsyncMock(),
        vector_storage=mock_vector_storage,
        embedding_provider=AsyncMock(
            embed_query=AsyncMock(return_value=Return.ok([0.1, 0.2, 0.3])),
        ),
    )


@pytest.mark.asyncio
async def test_cross_session_included_in_context(memory_service):
    """Verify cross_session field is present in memory context."""
    ctx = await memory_service.get_memory_context("s1", query="hello", project_id="r1")
    assert "cross_session" in ctx
    assert isinstance(ctx["cross_session"], list)
    assert "history" in ctx
    assert "summary" in ctx


@pytest.mark.asyncio
async def test_cross_session_skipped_without_query(memory_service):
    """Verify cross_session search is skipped when no query is provided."""
    ctx = await memory_service.get_memory_context("s1")
    assert ctx["cross_session"] == []


@pytest.mark.asyncio
async def test_cross_session_skipped_without_vector_storage(mock_repo):
    """Verify graceful degradation when vector storage is not configured."""
    svc = MongoMemoryService(
        chat_history_repo=mock_repo,
        generator=AsyncMock(),
        vector_storage=None,
        embedding_provider=None,
    )
    ctx = await svc.get_memory_context("s1", query="test", project_id="r1")
    assert ctx["cross_session"] == []


@pytest.mark.asyncio
async def test_cross_session_filters_current_session(
    memory_service, mock_vector_storage
):
    """Verify search excludes current session messages."""
    mock_vector_storage.search.return_value = [
        {
            "score": 0.92,
            "metadata": {
                "session_id": "s2",
                "role": "assistant",
                "content": "async in Rust uses futures",
            },
        },
    ]
    ctx = await memory_service.get_memory_context(
        "s1", query="async rust", project_id="r1"
    )
    assert len(ctx["cross_session"]) == 1
    assert ctx["cross_session"][0]["session_id"] == "s2"
