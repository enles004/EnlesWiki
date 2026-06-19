import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from src.adapters.enles_wiki.services.cost_tracker import SQLCostTracker


def _make_tracker():
    uow = MagicMock()
    uow.llm_usage_repository.add = AsyncMock()
    uow.commit = AsyncMock()
    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=uow)
    ctx.__aexit__ = AsyncMock(return_value=False)

    llm_config = MagicMock()
    llm_config.estimate_cost.return_value = 0.0042
    tracker = SQLCostTracker(llm_config, lambda: ctx)
    return tracker, uow


def test_track_from_response_parses_langchain_usage_metadata():
    """LangChain AIMessage uses input_tokens/output_tokens and stores the
    model name in response_metadata — both must be picked up."""
    tracker, uow = _make_tracker()

    response = MagicMock(spec=["usage_metadata", "response_metadata"])
    response.usage_metadata = {
        "input_tokens": 120,
        "output_tokens": 45,
        "total_tokens": 165,
    }
    response.response_metadata = {"model_name": "gpt-4o-mini"}

    asyncio.run(tracker.track_from_response(response, purpose="answer", user_id="u1"))

    uow.llm_usage_repository.add.assert_called_once()
    log = uow.llm_usage_repository.add.call_args.args[0]
    assert log.prompt_tokens == 120
    assert log.completion_tokens == 45
    assert log.total_tokens == 165
    assert log.model == "gpt-4o-mini"
    assert log.user_id == "u1"
    uow.commit.assert_called_once()


def test_track_from_response_parses_openai_style_keys():
    tracker, uow = _make_tracker()

    response = MagicMock(spec=["usage_metadata", "response_metadata"])
    response.usage_metadata = {"prompt_tokens": 10, "completion_tokens": 5}
    response.response_metadata = {}

    asyncio.run(tracker.track_from_response(response, purpose="classify"))

    log = uow.llm_usage_repository.add.call_args.args[0]
    assert log.prompt_tokens == 10
    assert log.completion_tokens == 5


def test_track_from_response_skips_without_usage():
    tracker, uow = _make_tracker()
    response = MagicMock(spec=["usage_metadata"])
    response.usage_metadata = None

    asyncio.run(tracker.track_from_response(response, purpose="answer"))

    uow.llm_usage_repository.add.assert_not_called()


def _make_chunk(content="", usage=None, meta=None):
    chunk = MagicMock(spec=["content", "usage_metadata", "response_metadata"])
    chunk.content = content
    chunk.usage_metadata = usage
    chunk.response_metadata = meta or {}
    return chunk


def test_astream_answer_tracks_streaming_usage():
    """The streamed chat answer must record usage from the final usage chunk,
    attributed to the requesting user and repo."""
    from src.adapters.enles_wiki.llm.enles_generator import EnlesGenerator

    generator = EnlesGenerator.__new__(EnlesGenerator)
    generator._cost_tracker = MagicMock()
    generator._cost_tracker.track = AsyncMock()
    generator._load_llm_config = AsyncMock(return_value={})

    async def fake_astream(messages):
        yield _make_chunk("Hello ")
        yield _make_chunk("world")
        yield _make_chunk(
            "",
            usage={"input_tokens": 200, "output_tokens": 80, "total_tokens": 280},
            meta={"model_name": "gpt-4o"},
        )

    llm = MagicMock()
    llm.model_name = "gpt-4o"
    llm.astream = fake_astream
    generator._get_llm = MagicMock(return_value=llm)

    async def consume():
        tokens = []
        async for t in generator.astream_answer(
            "q", "ctx", user_id="u1", repo_id="r1"
        ):
            tokens.append(t)
        return tokens

    tokens = asyncio.run(consume())

    assert tokens == ["Hello ", "world"]
    generator._cost_tracker.track.assert_called_once_with(
        purpose="answer",
        model="gpt-4o",
        prompt_tokens=200,
        completion_tokens=80,
        user_id="u1",
        repo_id="r1",
    )


def test_record_admin_action_persists_audit_log():
    from src.api.routes.admin.audit_log import record_admin_action

    session = MagicMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.close = AsyncMock()

    with patch("src.dependencies.get_session_factory", return_value=lambda: session):
        asyncio.run(
            record_admin_action(
                admin_id="a1",
                action="user.block",
                target_type="user",
                target_id="u1",
                details={"email": "x@y.z"},
            )
        )

    session.add.assert_called_once()
    log = session.add.call_args.args[0]
    assert log.admin_id == "a1"
    assert log.action == "user.block"
    assert log.target_type == "user"
    assert log.target_id == "u1"
    session.commit.assert_called_once()
    session.close.assert_called_once()
