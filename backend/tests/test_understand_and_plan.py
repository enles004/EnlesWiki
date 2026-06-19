import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.domain.retrieval_plan import QueryMode


def _make_skill_registry():
    tmp_path = Path(tempfile.mkdtemp())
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
modes:
  fast: [hybrid_search]
  thinking: [hybrid_search]
inputs: {}
outputs: {}
fallback:
  retry: {enabled: false, max: 0, backoff_ms: 0}
  escalate_to: []
---
Zed prompt
"""
    )
    return SkillRegistry(tmp_path)


_COMBINED_JSON = json.dumps(
    {
        "understanding": {
            "summary": "how auth works",
            "intent": "ask",
            "kind": "code_question",
            "needs_docs": True,
            "needs_code": True,
            "search_queries": ["auth flow", "jwt verify"],
            "entities": ["AuthService"],
        },
        "plan": {
            "reasoning": "retrieval only",
            "steps": [
                {
                    "step_id": 1,
                    "agent_id": "zed",
                    "tool": "hybrid_search",
                    "inputs": {"query": "auth flow", "top_k": 5},
                    "group": 0,
                    "success_criteria": "snippets found",
                }
            ],
        },
    }
)


def _ok_result(value):
    r = MagicMock()
    r.is_ok.return_value = True
    r.is_err.return_value = False
    r.ok_value = value
    return r


def _make_faris(generator):
    from src.adapters.enles_wiki.agents.team.faris.agent import FarisLeader

    return FarisLeader(
        agents={}, skill_registry=_make_skill_registry(), generator=generator
    )


def test_understand_and_plan_single_llm_call():
    """understand_query + llm_plan used to be two sequential LLM round-trips
    (~15s each on DeepSeek) — they must merge into ONE call."""
    calls = []

    async def mock_generate(query, name, profile_name):
        calls.append(profile_name)
        return _ok_result(_COMBINED_JSON)

    gen = AsyncMock()
    gen.generate = mock_generate
    faris = _make_faris(gen)

    understanding, plan = asyncio.run(
        faris.understand_and_plan("how does auth work?", QueryMode.FAST)
    )

    assert len(calls) == 1
    assert understanding.kind == "code_question"
    assert understanding.search_queries == ["auth flow", "jwt verify"]
    assert [s.agent_id for s in plan.steps] == ["zed"]


def test_invalid_plan_falls_back_but_keeps_understanding():
    bad = json.loads(_COMBINED_JSON)
    bad["plan"]["steps"][0]["agent_id"] = "nonexistent_agent"

    async def mock_generate(query, name, profile_name):
        return _ok_result(json.dumps(bad))

    gen = AsyncMock()
    gen.generate = mock_generate
    faris = _make_faris(gen)

    understanding, plan = asyncio.run(
        faris.understand_and_plan("how does auth work?", QueryMode.FAST)
    )

    assert understanding.summary == "how auth works"
    # Fallback plan still routes retrieval through zed.
    assert any(s.agent_id == "zed" for s in plan.steps)


def test_generator_failure_returns_safe_defaults():
    err = MagicMock()
    err.is_ok.return_value = False
    err.is_err.return_value = True

    async def mock_generate(query, name, profile_name):
        return err

    gen = AsyncMock()
    gen.generate = mock_generate
    faris = _make_faris(gen)

    understanding, plan = asyncio.run(
        faris.understand_and_plan("hello", QueryMode.FAST)
    )

    assert understanding.summary == "hello"
    assert any(s.agent_id == "zed" for s in plan.steps)


def test_orchestrate_with_pre_plan_skips_planner_llm():
    """When answer.py already has the merged plan, orchestrate must not spend
    another LLM round on planning."""
    gen = AsyncMock()
    gen.generate = AsyncMock(side_effect=AssertionError("no LLM call expected"))
    faris = _make_faris(gen)

    understanding, plan = None, None

    async def run():
        u_gen = AsyncMock()

        async def mock_generate(query, name, profile_name):
            return _ok_result(_COMBINED_JSON)

        u_gen.generate = mock_generate
        u, p = await _make_faris(u_gen).understand_and_plan("q", QueryMode.FAST)
        # No agents registered → steps are skipped, but planning must not call the LLM.
        return await faris.orchestrate(
            query="q",
            project_id="p1",
            mode=QueryMode.FAST,
            pre_understanding=u,
            pre_plan=p,
        )

    result = asyncio.run(run())
    assert result.status == "success"
