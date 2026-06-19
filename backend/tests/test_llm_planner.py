import pytest
from unittest.mock import MagicMock

from src.adapters.enles_wiki.services.retrieval_planner.llm_planner import (
    LLMRetrievalPlanner,
)
from src.adapters.enles_wiki.services.retrieval_planner.prompts import (
    FAST_PLANNER_PROMPT,
    THINKING_PLANNER_PROMPT,
)
from src.domain.retrieval_plan import QueryMode, RetrievalPlan
from src.app.enles_wiki.agents.orchestrator_state import IntentType


class AsyncMock(MagicMock):
    async def __call__(self, *args, **kwargs):
        return super().__call__(*args, **kwargs)


@pytest.fixture
def mock_generator():
    gen = MagicMock()
    gen.generate = AsyncMock()
    return gen


@pytest.mark.anyio
async def test_fast_plan_parses_json(mock_generator):
    mock_result = MagicMock()
    mock_result.is_ok.return_value = True
    mock_result.is_err.return_value = False
    mock_result.ok_value = '{"mode":"fast","query_type":"simple_semantic","queries":{"keyword":[],"semantic":["auth function"]},"retrieval":{"initial_top_k":5,"final_top_k":5,"iterations":1},"ranking":{"method":"hybrid","rerank":false},"filters":{"deduplicate":true,"aggressive_pruning":true,"diversity":false,"min_score":0.0},"context":{"max_chunks":5,"max_tokens":4000,"strategy":"flat"}}'
    mock_generator.generate.return_value = mock_result
    planner = LLMRetrievalPlanner(
        generator=mock_generator,
        fast_prompt=FAST_PLANNER_PROMPT,
        thinking_prompt=THINKING_PLANNER_PROMPT,
    )
    result = await planner.plan("What does auth do?", QueryMode.FAST, IntentType.ASK)
    assert result.is_ok()
    plan = result.ok_value
    assert plan.mode == QueryMode.FAST
    assert plan.retrieval.initial_top_k == 5
    assert plan.retrieval.iterations == 1


@pytest.mark.anyio
async def test_thinking_plan_parses_json(mock_generator):
    mock_result = MagicMock()
    mock_result.is_ok.return_value = True
    mock_result.is_err.return_value = False
    mock_result.ok_value = '{"mode":"thinking","query_type":"complex","queries":{"keyword":["auth","middleware"],"semantic":["how does authentication work"]},"retrieval":{"initial_top_k":30,"final_top_k":10,"iterations":2},"ranking":{"method":"hybrid","rerank":true},"filters":{"deduplicate":true,"aggressive_pruning":false,"diversity":true,"min_score":0.2},"context":{"max_chunks":10,"max_tokens":12000,"strategy":"grouped"}}'
    mock_generator.generate.return_value = mock_result
    planner = LLMRetrievalPlanner(
        generator=mock_generator,
        fast_prompt=FAST_PLANNER_PROMPT,
        thinking_prompt=THINKING_PLANNER_PROMPT,
    )
    result = await planner.plan(
        "How does auth middleware work?", QueryMode.THINKING, IntentType.ASK
    )
    assert result.is_ok()
    plan = result.ok_value
    assert plan.mode == QueryMode.THINKING
    assert plan.retrieval.iterations == 2
    assert plan.ranking.rerank is True


@pytest.mark.anyio
async def test_planner_fallback_on_error(mock_generator):
    mock_result = MagicMock()
    mock_result.is_ok.return_value = False
    mock_result.is_err.return_value = True
    mock_result.err_value = MagicMock(message="LLM error")
    mock_generator.generate.return_value = mock_result
    planner = LLMRetrievalPlanner(
        generator=mock_generator,
        fast_prompt=FAST_PLANNER_PROMPT,
        thinking_prompt=THINKING_PLANNER_PROMPT,
    )
    result = await planner.plan("test", QueryMode.FAST, IntentType.ASK)
    assert result.is_ok()
    plan = result.ok_value
    assert plan.mode == QueryMode.FAST
    assert plan.retrieval.initial_top_k == 5
