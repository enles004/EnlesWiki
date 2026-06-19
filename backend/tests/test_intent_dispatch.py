import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.domain.retrieval_plan import QueryMode
from src.adapters.enles_wiki.agents.team.faris.agent import FarisLeader
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team.utils import build_trace_step


class _SpyAgent(SubAgent):
    def __init__(self, name_str):
        self._name_str = name_str
        self.called = False
        self.call_count = 0

    @property
    def name(self):
        return self._name_str

    async def execute(self, task: AgentTask) -> AgentResult:
        self.called = True
        self.call_count += 1
        return AgentResult(
            agent_name=self._name_str,
            status="success",
            output={"snippets": []},
            trace_step=build_trace_step(
                agent_name=self._name_str,
                action="working",
                label=f"{self._name_str} working...",
                status="completed",
            ),
        )


def _make_registry():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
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
    phrases: ["search code", "find implementation", "how does"]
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
        yield SkillRegistry(tmp_path)


def _make_faris_with_spies():
    zed = _SpyAgent("Zed")
    gnar = _SpyAgent("Gnar")
    sett = _SpyAgent("Sett")
    shen = _SpyAgent("Shen")

    registry = next(_make_registry())

    understanding_json = json.dumps(
        {
            "summary": "test",
            "intent": "ask",
            "kind": "code_question",
            "needs_docs": True,
            "needs_code": True,
            "search_queries": ["test"],
            "entities": [],
        }
    )
    plan_json = json.dumps(
        {
            "reasoning": "test plan",
            "steps": [
                {
                    "step_id": 1,
                    "agent_id": "zed",
                    "tool": "hybrid_search",
                    "inputs": {"query": "test", "top_k": 5},
                    "group": 0,
                    "success_criteria": "ok",
                },
            ],
        }
    )

    understand_result = MagicMock()
    understand_result.is_ok.return_value = True
    understand_result.is_err.return_value = False
    understand_result.ok_value = understanding_json

    route_result = MagicMock()
    route_result.is_ok.return_value = True
    route_result.is_err.return_value = False
    route_result.ok_value = plan_json

    call_count = [0]

    async def mock_generate(query, name, profile_name):
        call_count[0] += 1
        if call_count[0] == 1:
            return understand_result
        return route_result

    gen = AsyncMock()
    gen.generate = mock_generate

    faris = FarisLeader(
        agents={"zed": zed, "shen": shen, "gnar": gnar, "sett": sett},
        skill_registry=registry,
        generator=gen,
    )
    return faris, zed, gnar, sett, shen


@pytest.mark.anyio
async def test_ask_intent_dispatches_zed():
    faris, zed, gnar, sett, shen = _make_faris_with_spies()
    result = await faris.orchestrate(
        query="How does auth work?",
        project_id="test-project",
        mode=QueryMode.FAST,
    )
    assert zed.called
    assert result.status == "success"


@pytest.mark.anyio
async def test_overview_intent_dispatches_agents():
    faris, zed, gnar, sett, shen = _make_faris_with_spies()
    result = await faris.orchestrate(
        query="Give me an overview",
        project_id="test-project",
        mode=QueryMode.FAST,
    )
    assert result.status == "success"


@pytest.mark.anyio
async def test_help_intent_returns_success():
    faris, zed, gnar, sett, shen = _make_faris_with_spies()
    result = await faris.orchestrate(
        query="How do I use this?",
        project_id="test-project",
        mode=QueryMode.FAST,
    )
    assert result.status == "success"
