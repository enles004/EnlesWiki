import pytest
import anyio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
import json

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.domain.retrieval_plan import QueryMode
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry


class MockAgent(SubAgent):
    name = "MockAgent"

    def __init__(self, result: AgentResult):
        self._result = result

    async def execute(self, task: AgentTask) -> AgentResult:
        return self._result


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


def _make_mock_generator():
    gen = AsyncMock()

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

    call_count = [0]

    async def mock_generate(query, name, profile_name):
        call_count[0] += 1
        if call_count[0] == 1:
            return understand_result
        return route_result

    gen.generate = mock_generate
    return gen


def test_agent_task_defaults():
    task = AgentTask(agent_name="Zed", query="test")
    assert task.agent_name == "Zed"
    assert task.mode == QueryMode.FAST
    assert task.context == {}
    assert task.intent == "answer"


def test_agent_result_defaults():
    result = AgentResult(agent_name="Shen")
    assert result.status == "success"
    assert result.output == {}
    assert result.followup_requests == []
    assert result.trace_step == {}


@pytest.mark.anyio
async def test_sub_agent_interface():
    expected = AgentResult(
        agent_name="MockAgent",
        status="success",
        output={"found": 3},
        trace_step={
            "step": "mock",
            "label": "mock step",
            "status": "completed",
            "meta": {},
        },
    )
    agent = MockAgent(expected)
    task = AgentTask(agent_name="MockAgent", query="test")
    result = await agent.execute(task)
    assert result.agent_name == "MockAgent"
    assert result.output["found"] == 3


def test_zed_retriever_instantiation():
    from src.adapters.enles_wiki.agents.team.zed import ZedRetriever

    zed = ZedRetriever(retriever=MagicMock())
    assert zed.name == "Zed"


def test_gnar_instantiation():
    from src.adapters.enles_wiki.agents.team.gnar import GnarGraphAnalyst

    gnar = GnarGraphAnalyst(
        graph_traversal=MagicMock(),
        code_search=MagicMock(),
        generator=MagicMock(),
    )
    assert gnar.name == "Gnar"


def test_sett_instantiation():
    from src.adapters.enles_wiki.agents.team.sett import SettCodeReviewer

    sett = SettCodeReviewer(generator=MagicMock())
    assert sett.name == "Sett"


def test_shen_instantiation():
    from src.adapters.enles_wiki.agents.team.shen import ShenFactChecker

    shen = ShenFactChecker(generator=MagicMock())
    assert shen.name == "Shen"


def test_hwei_instantiation():
    from src.adapters.enles_wiki.agents.team.hwei import HweiDiagramIllustrator

    hwei = HweiDiagramIllustrator(generator=MagicMock())
    assert hwei.name == "Hwei"


def test_faris_instantiation():
    from src.adapters.enles_wiki.agents.team.faris import FarisLeader

    registry = _make_skill_registry()
    mock_agent = MagicMock()
    faris = FarisLeader(
        agents={"zed": mock_agent, "shen": mock_agent},
        skill_registry=registry,
        generator=MagicMock(),
    )
    assert faris.name == "Faris"


def test_faris_with_all_agents():
    from src.adapters.enles_wiki.agents.team.faris import FarisLeader

    registry = _make_skill_registry()
    mock_agent = MagicMock()
    faris = FarisLeader(
        agents={
            "zed": mock_agent,
            "shen": mock_agent,
            "gnar": mock_agent,
            "sett": mock_agent,
        },
        skill_registry=registry,
        generator=MagicMock(),
    )
    assert faris.name == "Faris"


@pytest.mark.anyio
async def test_faris_fast_mode_uses_zed():
    from src.adapters.enles_wiki.agents.team.faris import FarisLeader

    zed = AsyncMock()
    zed.name = "Zed"
    zed.execute = AsyncMock(
        return_value=AgentResult(
            agent_name="Zed",
            output={"snippets": [{"node_id": "1", "file_path": "a.py", "score": 0.9}]},
            trace_step={
                "step": "zed_retrieving",
                "label": "Zed is searching...",
                "status": "completed",
                "meta": {"agent": "Zed", "queries": 1, "results": 1},
            },
        )
    )

    registry = _make_skill_registry()
    gen = _make_mock_generator()

    faris = FarisLeader(agents={"zed": zed}, skill_registry=registry, generator=gen)
    result = await faris.orchestrate(
        query="test query",
        project_id="proj1",
        mode=QueryMode.FAST,
    )

    assert zed.execute.called
    assert len(result.context) == 1
    assert result.context[0]["node_id"] == "1"
    assert result.status == "success"


@pytest.mark.anyio
async def test_faris_thinking_mode_uses_agents():
    from src.adapters.enles_wiki.agents.team.faris import FarisLeader

    zed = AsyncMock()
    zed.name = "Zed"
    zed.execute = AsyncMock(
        return_value=AgentResult(
            agent_name="Zed",
            output={"snippets": [{"node_id": "1", "file_path": "a.py", "score": 0.9}]},
            trace_step={
                "step": "zed_retrieving",
                "label": "Zed...",
                "status": "completed",
                "meta": {"agent": "Zed"},
            },
        )
    )

    gnar = AsyncMock()
    gnar.name = "Gnar"
    gnar.execute = AsyncMock(
        return_value=AgentResult(
            agent_name="Gnar",
            output={"nodes": [], "edges": []},
            trace_step={
                "step": "gnar_analyzing",
                "label": "Gnar...",
                "status": "completed",
                "meta": {"agent": "Gnar"},
            },
        )
    )

    sett = AsyncMock()
    sett.name = "Sett"
    sett.execute = AsyncMock(
        return_value=AgentResult(
            agent_name="Sett",
            output={"quality_score": 8, "issues": []},
            trace_step={
                "step": "sett_reviewing",
                "label": "Sett...",
                "status": "completed",
                "meta": {"agent": "Sett"},
            },
        )
    )

    registry = _make_skill_registry()
    gen = _make_mock_generator()

    faris = FarisLeader(
        agents={"zed": zed, "gnar": gnar, "sett": sett},
        skill_registry=registry,
        generator=gen,
    )
    result = await faris.orchestrate(
        query="test query",
        project_id="proj1",
        mode=QueryMode.THINKING,
    )

    assert zed.execute.called
    assert result.status == "success"


def test_dependencies_get_faris_leader():
    import inspect
    from src.dependencies import get_faris_leader

    assert callable(get_faris_leader)
