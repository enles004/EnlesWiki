import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.faris import FarisLeader
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team.utils import build_trace_step
from src.domain.retrieval_plan import QueryMode


class _MockSubAgent(SubAgent):
    def __init__(self, name_str, output=None):
        self._name_str = name_str
        self._output = output or {"snippets": []}
        self.calls: list[AgentTask] = []
        self.name = name_str
        self.role = f"{name_str} role"
        self.description = f"{name_str} description"

    async def execute(self, task: AgentTask) -> AgentResult:
        self.calls.append(task)
        return AgentResult(
            agent_name=self._name_str,
            status="success",
            output=self._output,
            trace_step=build_trace_step(
                agent_name=self._name_str,
                action="working",
                label=f"{self._name_str} is working...",
                status="completed",
            ),
        )


def _make_registry():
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
    return SkillRegistry(tmp_path)


def _build_faris():
    zed = _MockSubAgent("Zed", {"snippets": [{"node_id": "n1", "score": 0.8}]})
    gnar = _MockSubAgent(
        "Gnar", {"nodes": [], "edges": [], "call_chains": [], "modules": []}
    )
    sett = _MockSubAgent(
        "Sett",
        {"quality_score": 7.0, "issues": [], "patterns": [], "recommendations": []},
    )
    shen = _MockSubAgent(
        "Shen", {"claims": [], "verified_count": 0, "flagged_count": 0}
    )

    registry = _make_registry()

    understanding_json = json.dumps(
        {
            "summary": "test query",
            "intent": "ask",
            "kind": "code_question",
            "needs_docs": True,
            "needs_code": True,
            "search_queries": ["test query"],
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
                    "inputs": {"query": "test query", "top_k": 5},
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

    draft_result = MagicMock()
    draft_result.is_ok.return_value = True
    draft_result.is_err.return_value = False
    draft_result.ok_value = "draft answer"

    call_count = [0]

    async def mock_generate(query, name, profile_name):
        call_count[0] += 1
        if name == "draft":
            return draft_result
        if call_count[0] == 1:
            return understand_result
        return route_result

    gen = AsyncMock()
    gen.generate = mock_generate

    faris = FarisLeader(
        agents={"zed": zed, "gnar": gnar, "sett": sett, "shen": shen},
        skill_registry=registry,
        generator=gen,
    )
    return faris, zed, gnar, sett, shen


@pytest.mark.anyio
async def test_full_fast_flow_emits_understanding_and_agent_steps():
    faris, zed, gnar, sett, shen = _build_faris()
    steps: list[dict] = []

    async def capture(step_data: dict):
        steps.append(step_data)

    result = await faris.orchestrate(
        query="How does auth work?",
        project_id="proj1",
        mode=QueryMode.FAST,
        step_callback=capture,
    )

    assert result.status == "success"
    step_names = [s["step"] for s in steps]
    assert "faris_understanding" in step_names
    assert "faris_planning" in step_names
    assert any("zed_" in s for s in step_names)

    understanding_step = next(s for s in steps if s["step"] == "faris_understanding" and s["status"] == "completed")
    assert understanding_step["meta"]["intent"] == "ask"


@pytest.mark.anyio
async def test_thinking_mode_with_sett():
    faris, zed, gnar, sett, shen = _build_faris()

    result = await faris.orchestrate(
        query="Overview of this repository",
        project_id="proj1",
        mode=QueryMode.THINKING,
    )

    assert result.status == "success"


@pytest.mark.anyio
async def test_all_agents_have_standard_interface():
    faris, zed, gnar, sett, shen = _build_faris()
    for agent in [zed, gnar, sett, shen]:
        desc = agent.describe()
        assert desc["name"]
        assert desc["role"]
        assert desc["description"]


@pytest.mark.anyio
async def test_trace_steps_have_standard_format():
    faris, zed, gnar, sett, shen = _build_faris()
    steps: list[dict] = []

    async def capture(step_data: dict):
        steps.append(step_data)

    await faris.orchestrate(
        query="How does this work?",
        project_id="proj1",
        mode=QueryMode.FAST,
        step_callback=capture,
    )

    for step in steps:
        assert "step" in step
        assert "label" in step
        assert "status" in step
        assert "meta" in step
        assert "agent" in step["meta"]
        assert "timestamp" in step
