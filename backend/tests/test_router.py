import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from src.adapters.enles_wiki.agents.team._base.router import (
    Router,
    RoutingResult,
)
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team._base.dispatch_plan import DispatchPlan


@pytest.fixture
def registry_with_skills(tmp_path):
    zed_dir = tmp_path / "zed"
    zed_dir.mkdir()
    (zed_dir / "skill.md").write_text(
        """---
id: zed
name: Zed
role: Retrieval
version: "1.0.0"
owner: retrieval
description: "Code retrieval"
priority: 10
routing:
  triggers:
    phrases: ["search code", "find implementation"]
    intent_tags: [code_search]
capabilities:
  hybrid_search:
    tool: hybrid_search
    description: "hybrid"
    inputs: [query, top_k]
  symbol_lookup:
    tool: symbol_lookup
    description: "symbol"
    inputs: [symbol_name]
modes:
  fast: [hybrid_search, symbol_lookup]
  thinking: [hybrid_search, symbol_lookup]
inputs: {}
outputs: {}
fallback:
  retry: {enabled: false, max: 0, backoff_ms: 0}
  escalate_to: []
---
Prompt
"""
    )
    gnar_dir = tmp_path / "gnar"
    gnar_dir.mkdir()
    (gnar_dir / "skill.md").write_text(
        """---
id: gnar
name: Gnar
role: Graph
version: "1.0.0"
owner: graph
description: "Graph"
priority: 20
routing:
  triggers:
    phrases: ["call chain", "who calls"]
    intent_tags: [call_graph]
capabilities:
  find_call_chain:
    tool: find_call_chain
    description: "find calls"
    inputs: [symbol_name]
modes:
  fast: [find_call_chain]
  thinking: [find_call_chain]
inputs: {}
outputs: {}
fallback:
  retry: {enabled: false, max: 0, backoff_ms: 0}
  escalate_to: []
---
Prompt
"""
    )
    return SkillRegistry(tmp_path)


# NOTE: fast_match (keyword phrase routing) was removed — agent selection is
# now done solely by the LLM planner (llm_plan), with _fallback_plan as the
# only non-LLM path. Its tests were deleted accordingly.


@pytest.mark.anyio
async def test_llm_plan_fallback_on_generator_failure(registry_with_skills):
    gen = MagicMock()
    gen.generate = AsyncMock(return_value=MagicMock(is_ok=lambda: False))
    router = Router(registry_with_skills, generator=gen)
    result = await router.llm_plan(
        query="test",
        understanding={"summary": "test", "kind": "code_question"},
        mode="fast",
    )
    assert result.plan is not None
    assert result.method == "llm_plan"
    assert len(result.plan.steps) >= 1
    assert result.plan.steps[0].agent_id == "zed"


def test_fallback_plan_always_includes_zed(registry_with_skills):
    router = Router(registry_with_skills)
    plan = router._fallback_plan(
        {"summary": "test", "search_queries": ["test"]}, "fast"
    )
    agent_ids = [s.agent_id for s in plan.steps]
    assert "zed" in agent_ids
