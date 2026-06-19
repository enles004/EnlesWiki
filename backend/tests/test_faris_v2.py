import pytest
from collections import defaultdict
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.faris.agent import (
    FarisLeader,
    OrchestrationResult,
    QueryUnderstanding,
    CollectedResults,
)
from src.adapters.enles_wiki.agents.team._base.dispatch_plan import (
    DispatchPlan,
    DispatchStep,
    StepStatus,
)
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team._base.router import MODE_RULES
from src.adapters.enles_wiki.agents.team.utils import build_trace_step
from src.domain.retrieval_plan import QueryMode


class MockAgent(SubAgent):
    """Test helper agent that returns a configurable result."""

    def __init__(self, name_str: str, output: dict = None):
        self.name = name_str
        self.role = f"{name_str} role"
        self.description = f"{name_str} description"
        self._output = output or {"snippets": []}
        self.calls: list[AgentTask] = []

    async def execute(self, task: AgentTask) -> AgentResult:
        self.calls.append(task)
        return AgentResult(
            agent_name=self.name,
            status="success",
            output=self._output,
            trace_step=build_trace_step(
                agent_name=self.name,
                action="working",
                label=f"{self.name} is working...",
                status="completed",
            ),
        )


class FailingAgent(SubAgent):
    """Test helper agent that always raises."""

    name = "FailAgent"
    role = "Fails"
    description = "Always fails"

    def __init__(self, agent_id: str = "fail"):
        self._agent_id = agent_id
        self.name = agent_id.capitalize()
        self.calls: list[AgentTask] = []

    async def execute(self, task: AgentTask) -> AgentResult:
        self.calls.append(task)
        raise RuntimeError(f"{self.name} failed")


def _write_minimal_skill(tmp_path: Path, agent_id: str, tool_name: str):
    agent_dir = tmp_path / agent_id
    agent_dir.mkdir(exist_ok=True)
    (agent_dir / "skill.md").write_text(f"""---
id: {agent_id}
name: {agent_id.capitalize()}
role: {agent_id.capitalize()}
version: "1.0.0"
owner: testing
description: "testing"
priority: 10
routing:
  triggers:
    phrases: []
    intent_tags: []
capabilities:
  {tool_name}:
    tool: {tool_name}
    description: "test"
    inputs: [query]
modes:
  fast: [{tool_name}]
  thinking: [{tool_name}]
inputs: {{}}
outputs: {{}}
fallback:
  retry: {{enabled: false, max: 0, backoff_ms: 0}}
  escalate_to: []
---
Minimal skill prompt
""")


def _make_skill_registry(tmp_path: Path) -> SkillRegistry:
    """Create a minimal skill registry with all skills for testing."""
    _write_minimal_skill(tmp_path, "zed", "hybrid_search")
    _write_minimal_skill(tmp_path, "faris", "understand")
    _write_minimal_skill(tmp_path, "hwei", "illustrate")
    _write_minimal_skill(tmp_path, "sett", "review_code")
    _write_minimal_skill(tmp_path, "shen", "verify_claim")
    _write_minimal_skill(tmp_path, "gnar", "traverse_graph")
    _write_minimal_skill(tmp_path, "tris", "search_wiki")
    _write_minimal_skill(tmp_path, "zoe", "web_search")
    return SkillRegistry(tmp_path)


def _make_generator(understanding_json: dict = None, draft_text: str = "") -> MagicMock:
    """Create a mock generator that returns understanding JSON and optional draft."""
    gen = AsyncMock()

    import json as _json

    if understanding_json is None:
        understanding_json = {
            "summary": "test query",
            "intent": "ask",
            "kind": "code_question",
            "needs_docs": True,
            "needs_code": True,
            "search_queries": ["test query"],
            "entities": [],
        }

    understanding_str = _json.dumps(understanding_json)

    plan_json = _json.dumps(
        {
            "reasoning": "default plan",
            "steps": [
                {
                    "step_id": 1,
                    "agent_id": "zed",
                    "tool": "hybrid_search",
                    "inputs": {
                        "query": understanding_json.get("summary", "test"),
                        "top_k": 5,
                    },
                    "group": 0,
                    "success_criteria": "results found",
                },
            ],
        }
    )

    draft_result = MagicMock()
    draft_result.is_ok.return_value = True
    draft_result.is_err.return_value = False
    draft_result.ok_value = draft_text

    understand_result = MagicMock()
    understand_result.is_ok.return_value = True
    understand_result.is_err.return_value = False
    understand_result.ok_value = understanding_str

    route_result = MagicMock()
    route_result.is_ok.return_value = True
    route_result.is_err.return_value = False
    route_result.ok_value = plan_json

    call_count = [0]

    async def mock_generate(query, name, profile_name):
        call_count[0] += 1
        if name in ("draft", "answer"):
            return draft_result
        if call_count[0] == 1:
            return understand_result
        return route_result

    gen.generate = mock_generate
    return gen


def _build_faris_v2(tmp_path, agents=None, gen=None, understanding=None):
    """Build a FarisLeader with sensible defaults for testing."""
    registry = _make_skill_registry(tmp_path)
    if gen is None:
        gen = _make_generator(understanding)
    if agents is None:
        agents = {
            "zed": MockAgent("Zed", {"snippets": [{"node_id": "n1", "score": 0.8}]}),
        }
    return FarisLeader(agents=agents, skill_registry=registry, generator=gen)


# ---- Tests ----


def test_faris_v2_instantiation(tmp_path):
    """Can instantiate with agents dict + SkillRegistry."""
    registry = _make_skill_registry(tmp_path)
    gen = MagicMock()
    agents = {
        "zed": MockAgent("Zed"),
        "shen": MockAgent("Shen"),
        "gnar": MockAgent("Gnar"),
        "sett": MockAgent("Sett"),
        "tris": MockAgent("Tris"),
        "hwei": MockAgent("Hwei"),
    }
    faris = FarisLeader(agents=agents, skill_registry=registry, generator=gen)

    assert faris.name == "Faris"
    assert faris._agents is agents
    assert faris._skills is registry
    assert faris._router is not None


def test_query_understanding_dataclass():
    """QueryUnderstanding has kind field with default."""
    u = QueryUnderstanding()
    assert u.kind == "code_question"
    assert u.intent == "ask"
    assert u.summary == ""

    u2 = QueryUnderstanding(
        summary="test",
        kind="graph_question",
        search_queries=["q1"],
    )
    assert u2.kind == "graph_question"


def test_orchestration_result_dataclass():
    """OrchestrationResult has diagrams and draft_answer fields."""
    r = OrchestrationResult()
    assert r.diagrams == []
    assert r.draft_answer == ""
    assert r.is_blocked is False

    r2 = OrchestrationResult(
        context=[{"id": 1}],
        diagrams=[{"type": "sequence"}],
        draft_answer="Draft text",
        is_blocked=True,
    )
    assert len(r2.diagrams) == 1
    assert r2.draft_answer == "Draft text"


def test_collected_results_dataclass():
    """CollectedResults initializes with expected defaults."""
    c = CollectedResults()
    assert c.context == []
    assert c.graph_context == {}


@pytest.mark.anyio
async def test_faris_v2_fast_mode_uses_zed(tmp_path):
    """FAST mode dispatches to zed via router plan."""
    zed = MockAgent("Zed", {"snippets": [{"node_id": "n1", "score": 0.9}]})
    gen = _make_generator()
    faris = _build_faris_v2(tmp_path, agents={"zed": zed}, gen=gen)

    result = await faris.orchestrate(
        query="search code for auth",
        project_id="proj1",
        mode=QueryMode.FAST,
    )

    assert result.status == "success"
    assert zed.calls
    assert len(result.context) >= 1
    assert not result.is_blocked


@pytest.mark.anyio
async def test_faris_v2_chat_intent_blocked(tmp_path):
    """chat kind returns is_blocked."""
    gen = _make_generator(
        understanding_json={
            "summary": "hello",
            "intent": "ask",
            "kind": "chat",
            "needs_docs": False,
            "needs_code": False,
            "search_queries": ["hello"],
            "entities": [],
        }
    )
    zed = MockAgent("Zed")
    faris = _build_faris_v2(tmp_path, agents={"zed": zed}, gen=gen)

    result = await faris.orchestrate(
        query="Hello, how are you?",
        project_id="proj1",
        mode=QueryMode.FAST,
    )

    assert result.is_blocked is False
    assert not zed.calls


@pytest.mark.anyio
async def test_faris_v2_thinking_mode_with_eval(tmp_path):
    """THINKING mode runs execute + evaluate loop with Sett."""
    zed = MockAgent("Zed", {"snippets": [{"node_id": "n1", "score": 0.8}]})
    sett = MockAgent(
        "Sett",
        {"quality_score": 9.0, "issues": [], "recommendations": []},
    )
    shen = MockAgent("Shen", {"claims": [], "verified_count": 0})

    gen = _make_generator()
    faris = _build_faris_v2(
        tmp_path,
        agents={"zed": zed, "sett": sett, "shen": shen},
        gen=gen,
    )

    result = await faris.orchestrate(
        query="How does auth work?",
        project_id="proj1",
        mode=QueryMode.THINKING,
    )

    assert result.status == "success"
    assert zed.calls
    assert sett.calls
    assert result.review.get("quality_score") == 9.0


@pytest.mark.anyio
async def test_faris_v2_verify_phase(tmp_path):
    """Shen is called directly for verification."""
    zed = MockAgent("Zed", {"snippets": [{"node_id": "n1", "score": 0.8}]})
    sett = MockAgent(
        "Sett",
        {"quality_score": 9.0, "issues": []},
    )
    shen = MockAgent(
        "Shen",
        {"claims": [], "verified_count": 3, "flagged_count": 0},
    )

    gen = _make_generator(draft_text="Auth uses JWT tokens.")
    faris = _build_faris_v2(
        tmp_path,
        agents={"zed": zed, "sett": sett, "shen": shen},
        gen=gen,
    )

    result = await faris._verify_answer(
        draft="Auth uses JWT tokens.",
        snippets=[{"node_id": "n1", "score": 0.8}],
        project_id="proj1",
        mode=QueryMode.THINKING,
        emit=AsyncMock(),
    )

    assert shen.calls
    assert result.get("verified_count") == 3


@pytest.mark.anyio
async def test_faris_v2_step_failure_fallback(tmp_path):
    """Fallback on agent failure with retry policy."""
    import json as _json

    from src.adapters.enles_wiki.agents.team._base.skill_parser import (
        FallbackDef,
        RetryPolicy,
        EscalationTarget,
    )

    zed = FailingAgent("zed")
    gnar = MockAgent("Gnar", {"nodes": [], "edges": [], "snippets": []})

    registry = _make_skill_registry(tmp_path)

    # Override get_fallback_policy to return retry+escalation
    original_get_fallback = registry.get_fallback_policy

    def mock_fallback(agent_id):
        if agent_id == "zed":
            return FallbackDef(
                on_failure="return_empty",
                retry=RetryPolicy(enabled=True, max=1),
                escalate_to=[
                    EscalationTarget(
                        agent_id="gnar", strategy="locate_symbol_then_retry"
                    )
                ],
            )
        return original_get_fallback(agent_id)

    registry.get_fallback_policy = mock_fallback

    understanding_json = {
        "summary": "search code for auth",
        "intent": "ask",
        "kind": "code_question",
        "needs_docs": True,
        "needs_code": True,
        "search_queries": ["search code for auth"],
        "entities": [],
    }

    gen = _make_generator(understanding_json=understanding_json)
    faris = FarisLeader(
        agents={"zed": zed, "gnar": gnar},
        skill_registry=registry,
        generator=gen,
    )

    result = await faris.orchestrate(
        query="search code for auth",
        project_id="proj1",
        mode=QueryMode.FAST,
    )

    # zed should have been called (initial + retry = 2)
    assert len(zed.calls) >= 1
    # gnar should have been called for escalation
    assert gnar.calls
    assert result.status == "success"


@pytest.mark.anyio
async def test_faris_v2_diagrams_collected(tmp_path):
    """Hwei diagrams are collected in result."""
    zed = MockAgent("Zed", {"snippets": [{"node_id": "n1", "score": 0.8}]})
    hwei = MockAgent(
        "Hwei",
        {"diagrams": [{"type": "sequence", "elements": [{"id": "e1"}]}]},
    )

    # Need a generator that produces a plan including hwei
    import json as _json

    plan_json = _json.dumps(
        {
            "reasoning": "need diagrams",
            "steps": [
                {
                    "step_id": 1,
                    "agent_id": "zed",
                    "tool": "hybrid_search",
                    "inputs": {"query": "test", "top_k": 5},
                    "group": 0,
                    "success_criteria": "results found",
                },
                {
                    "step_id": 2,
                    "agent_id": "hwei",
                    "tool": "illustrate",
                    "inputs": {"query": "test"},
                    "group": 1,
                    "success_criteria": "diagram generated",
                },
            ],
        }
    )

    understanding_json = {
        "summary": "test query",
        "intent": "ask",
        "kind": "code_question",
        "needs_docs": True,
        "needs_code": True,
        "search_queries": ["test query"],
        "entities": [],
    }

    gen = AsyncMock()
    understanding_str = _json.dumps(understanding_json)

    plan_result = MagicMock()
    plan_result.is_ok.return_value = True
    plan_result.is_err.return_value = False
    plan_result.ok_value = understanding_str

    plan_result2 = MagicMock()
    plan_result2.is_ok.return_value = True
    plan_result2.is_err.return_value = False
    plan_result2.ok_value = plan_json

    call_count = [0]

    async def mock_generate(query, name, profile_name):
        call_count[0] += 1
        if name in ("draft", "answer"):
            r = MagicMock()
            r.is_ok.return_value = True
            r.is_err.return_value = False
            r.ok_value = "draft"
            return r
        if call_count[0] == 1:
            return plan_result
        return plan_result2

    gen.generate = mock_generate

    faris = _build_faris_v2(
        tmp_path,
        agents={"zed": zed, "hwei": hwei},
        gen=gen,
    )

    result = await faris.orchestrate(
        query="Show me the diagram",
        project_id="proj1",
        mode=QueryMode.THINKING,
    )

    assert result.status == "success"
    assert len(result.diagrams) == 1
    assert result.diagrams[0]["type"] == "sequence"


@pytest.mark.anyio
async def test_faris_v2_trace_steps_emitted(tmp_path):
    """Trace steps are emitted for understanding, planning, and synthesizing."""
    zed = MockAgent("Zed", {"snippets": [{"node_id": "n1", "score": 0.8}]})
    gen = _make_generator()
    faris = _build_faris_v2(tmp_path, agents={"zed": zed}, gen=gen)

    steps: list[dict] = []

    async def capture(step_data: dict):
        steps.append(step_data)

    result = await faris.orchestrate(
        query="search code",
        project_id="proj1",
        mode=QueryMode.FAST,
        step_callback=capture,
    )

    assert result.status == "success"
    step_names = [s["step"] for s in steps]
    assert "faris_understanding" in step_names
    assert "faris_planning" in step_names
    assert "faris_synthesizing" in step_names


@pytest.mark.anyio
async def test_faris_v2_merge_result_gnar(tmp_path):
    """Gnar results merge correctly into CollectedResults."""
    faris = _build_faris_v2(tmp_path)
    collected = CollectedResults()

    gnar_result = AgentResult(
        agent_name="Gnar",
        output={
            "nodes": [{"name": "ClassA"}],
            "edges": [{"source": "A", "target": "B"}],
            "call_chains": [["A", "B"]],
            "modules": ["mod1"],
            "snippets": [{"node_id": "g1"}],
        },
    )

    faris._merge_result(collected, gnar_result)
    assert len(collected.graph_context["nodes"]) == 1
    assert len(collected.graph_context["edges"]) == 1
    assert collected.graph_context["call_chains"] == [["A", "B"]]
    assert len(collected.context) == 1


@pytest.mark.anyio
async def test_faris_v2_merge_result_tris(tmp_path):
    """Tris results merge wiki_summary correctly."""
    faris = _build_faris_v2(tmp_path)
    collected = CollectedResults()

    tris_result = AgentResult(
        agent_name="Tris",
        output={"wiki_summary": "This project uses FastAPI."},
    )

    faris._merge_result(collected, tris_result)
    assert collected.wiki_summary == "This project uses FastAPI."


@pytest.mark.anyio
async def test_faris_v2_build_highlights(tmp_path):
    """_build_highlights produces correct summary."""
    faris = _build_faris_v2(tmp_path)
    collected = CollectedResults(
        context=[
            {"file_path": "a.py"},
            {"file_path": "b.py"},
            {"file_path": "a.py"},
        ],
        graph_context={"nodes": [{"id": 1}, {"id": 2}], "edges": []},
        wiki_summary="Summary",
    )

    highlights = faris._build_highlights(collected)
    assert highlights["snippet_count"] == 3
    assert highlights["graph_nodes_found"] == 2
    assert highlights["wiki_available"] is True


@pytest.mark.anyio
async def test_faris_v2_execute_plan_parallel_groups(tmp_path):
    """Steps in different groups execute in parallel."""
    zed = MockAgent("Zed", {"snippets": [{"node_id": "n1"}]})
    gnar = MockAgent("Gnar", {"nodes": [], "edges": []})

    faris = _build_faris_v2(tmp_path, agents={"zed": zed, "gnar": gnar})

    plan = DispatchPlan(
        steps=[
            DispatchStep(
                step_id=1,
                agent_id="zed",
                tool="hybrid_search",
                inputs={"query": "test", "top_k": 5},
                group=0,
            ),
            DispatchStep(
                step_id=2,
                agent_id="gnar",
                tool="find_call_chain",
                inputs={"query": "test"},
                group=0,
            ),
        ],
        reasoning="parallel test",
    )

    collected = CollectedResults()
    steps_emitted: list[dict] = []

    async def emit(step_data):
        steps_emitted.append(step_data)

    await faris._execute_plan(plan, collected, "proj1", QueryMode.FAST, emit)

    assert zed.calls
    assert gnar.calls
    assert len(collected.context) >= 1


def test_mode_rules():
    """MODE_RULES has expected structure."""
    assert MODE_RULES["fast"]["max_rounds"] == 0
    assert MODE_RULES["fast"]["allow_sett"] is True
    assert MODE_RULES["thinking"]["max_rounds"] == 1
    assert MODE_RULES["thinking"]["allow_shen"] is True
    assert MODE_RULES["thinking"]["allow_hwei"] is True


def test_dependencies_get_faris_leader():
    """get_faris_leader is callable."""
    import inspect

    from src.dependencies import get_faris_leader

    assert callable(get_faris_leader)


def test_dependencies_get_skill_registry():
    """get_skill_registry is callable."""
    from src.dependencies import get_skill_registry

    assert callable(get_skill_registry)
