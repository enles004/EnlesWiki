import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import json
from unittest.mock import AsyncMock, MagicMock, patch

from src.api.routes.chat import answer as answer_module
from src.api.schemas.chat import ChatQueryRequest


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    events = []
    for block in raw.split("\n\n"):
        if not block.strip():
            continue
        lines = block.split("\n")
        event = lines[0].removeprefix("event: ")
        data = json.loads(lines[1].removeprefix("data: "))
        events.append((event, data))
    return events


async def _run_rag_answer(answer_chunks: list[str]) -> list[tuple[str, dict]]:
    """Drive graph_rag_answer through the RAG path with everything stubbed."""
    session_result = MagicMock()
    session_result.is_err.return_value = False
    session_result.ok_value.session_id = "sess-1"
    session_result.ok_value.session_title = "Title"
    prepare_uc = MagicMock()
    prepare_uc.execute = AsyncMock(return_value=session_result)

    memory_service = MagicMock()
    memory_service.get_memory_context = AsyncMock(return_value=None)
    memory_service.update_summary = AsyncMock()

    understanding = MagicMock(kind="search")
    orchestrate_result = MagicMock(
        context=[],
        graph_context={},
        wiki_summary="",
        diagrams=[],
        is_blocked=False,
    )
    orchestrator = MagicMock()
    orchestrator.understand_and_plan = AsyncMock(
        return_value=(understanding, MagicMock())
    )
    orchestrator.orchestrate = AsyncMock(return_value=orchestrate_result)

    async def fake_stream(**_kwargs):
        for chunk in answer_chunks:
            yield chunk

    generator = MagicMock()
    generator.astream_answer = fake_stream

    citation_service = MagicMock()
    citation_service.build.return_value = []
    citation_service.enrich = AsyncMock(return_value=[])

    save_uc_cls = MagicMock()
    save_uc_cls.return_value.execute = AsyncMock()

    project_context_service = MagicMock()
    project_context_service.get_project_context = AsyncMock(return_value="")

    fake_learning_queue = MagicMock()
    with patch.multiple(
        answer_module,
        PrepareChatSessionUseCase=MagicMock(return_value=prepare_uc),
        SaveChatMessagesUseCase=save_uc_cls,
        get_memory_service=MagicMock(return_value=memory_service),
        get_faris_leader=MagicMock(return_value=orchestrator),
        get_enles_generator=MagicMock(return_value=generator),
        get_citation_service=MagicMock(return_value=citation_service),
        get_qdrant_storage=MagicMock(),
        get_gemini_provider=MagicMock(),
        get_neo4j_agent_memory_client=MagicMock(),
        set_usage_context=MagicMock(),
    ), patch.dict(
        sys.modules,
        {
            "src.adapters.services.workers.celery.task_queues.learning_task_queue": fake_learning_queue
        },
    ):
        response = await answer_module.graph_rag_answer(
            request=MagicMock(),
            payload=ChatQueryRequest(query="How does auth work?", project_id="repo-1"),
            user_id="user-1",
            unit_of_work=MagicMock(),
            project_context_service=project_context_service,
        )
        raw = ""
        async for part in response.body_iterator:
            raw += part
    return _parse_sse(raw)


async def test_rag_path_emits_done_with_suggested_questions():
    """The composer stays stuck on pause and suggestion chips never render
    when the RAG path forgets to emit the terminal done event — it was once
    deleted together with the citation-graph block."""
    events = await _run_rag_answer(
        [
            "Auth lives in `AuthService`.",
            "\n\n## SUGGESTED_QUESTIONS\n",
            "1. Where is the token refreshed?\n",
            "2. How are roles checked?\n",
        ]
    )
    by_type = dict(events)

    assert "done" in by_type
    assert by_type["done"]["session_id"] == "sess-1"
    assert by_type["done"]["suggested_questions"] == [
        "Where is the token refreshed?",
        "How are roles checked?",
    ]
    # done must terminate the stream after the citations payload
    types = [e for e, _ in events]
    assert types.index("done") > types.index("context")


async def test_rag_path_holds_suggestion_block_out_of_tokens():
    events = await _run_rag_answer(
        [
            "Auth lives in `AuthService`.",
            "\n\n## SUGGESTED_QUESTIONS\n1. Where is the token refreshed?\n",
        ]
    )
    visible = "".join(d["content"] for e, d in events if e == "token")
    assert "SUGGESTED_QUESTIONS" not in visible
    assert visible.rstrip() == "Auth lives in `AuthService`."
