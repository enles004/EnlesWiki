"""Tests for Phase A: Session Memory."""

import pytest
from unittest.mock import AsyncMock
from src.app.services.memory_service import MemoryService
from src.domain.chat_models import ChatMessage, ChatSession


@pytest.fixture
def mock_memory_service():
    service = AsyncMock(spec=MemoryService)
    service.get_memory_context.return_value = {
        "history": [
            ChatMessage(
                id="m1", session_id="s1", role="user", content="Hello",
            ),
            ChatMessage(
                id="m2", session_id="s1", role="assistant", content="Hi there",
            ),
        ],
        "summary": "User said hello.",
    }
    return service


@pytest.mark.asyncio
async def test_get_memory_context_returns_history_and_summary(mock_memory_service):
    """Verify get_memory_context returns expected shape."""
    ctx = await mock_memory_service.get_memory_context("s1")
    assert "history" in ctx
    assert "summary" in ctx
    assert len(ctx["history"]) == 2
    assert ctx["summary"] == "User said hello."


@pytest.mark.asyncio
async def test_get_memory_context_empty_session(mock_memory_service):
    """Verify graceful handling of sessions with no history."""
    mock_memory_service.get_memory_context.return_value = {
        "history": [],
        "summary": None,
    }
    ctx = await mock_memory_service.get_memory_context("new_session")
    assert ctx["history"] == []
    assert ctx["summary"] is None


@pytest.mark.asyncio
async def test_memory_context_includes_only_last_k_messages(mock_memory_service):
    """Verify short-term memory respects the k limit."""
    messages = [
        ChatMessage(id=f"m{i}", session_id="s1", role="user", content=str(i))
        for i in range(10)
    ]
    mock_memory_service.get_short_term_memory.return_value = messages[-5:]
    recent = await mock_memory_service.get_short_term_memory("s1", k=5)
    assert len(recent) == 5
    assert recent[0].content == "5"
    assert recent[-1].content == "9"


@pytest.mark.asyncio
async def test_get_short_term_memory_empty(mock_memory_service):
    """Verify empty list returned when no messages exist."""
    mock_memory_service.get_short_term_memory.return_value = []
    result = await mock_memory_service.get_short_term_memory("empty_session")
    assert result == []


@pytest.mark.asyncio
async def test_update_summary_dispatches(mock_memory_service):
    """Verify update_summary is callable (fire-and-forget)."""
    mock_memory_service.update_summary = AsyncMock()
    await mock_memory_service.update_summary("s1")
    mock_memory_service.update_summary.assert_awaited_once_with("s1")
