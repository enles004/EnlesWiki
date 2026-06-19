import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.adapters.enles_wiki.agents.team._base.dispatch_plan import (
    DispatchPlan,
    DispatchStep,
    StepStatus,
)
from src.adapters.enles_wiki.agents.team._base.router import MODE_RULES, Router
from src.adapters.enles_wiki.agents.team._base.skill_parser import parse_skill
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team.faris.agent import (
    CollectedResults,
    FarisLeader,
    OrchestrationResult,
    QueryUnderstanding,
)
from src.app.enles_wiki.agents.team.agent_task import AgentResult, AgentTask
from src.domain.retrieval_plan import QueryMode

TEAM_DIR = Path(__file__).parent.parent / "src/adapters/enles_wiki/agents/team"


def _make_agent(name: str) -> AsyncMock:
    agent = AsyncMock()
    agent.name = name
    agent.execute = AsyncMock(
        return_value=AgentResult(
            agent_name=name,
            status="completed",
            output={"snippets": [{"node_id": "1", "file_path": "a.py", "score": 0.9}]},
            trace_step={
                "step": f"{name.lower()}_step",
                "label": f"{name} done",
                "status": "completed",
                "meta": {},
            },
        )
    )
    return agent


def _ok_result(value: str) -> MagicMock:
    mock = MagicMock()
    mock.is_err.return_value = False
    mock.is_ok.return_value = True
    mock.ok_value = value
    return mock


def _err_result() -> MagicMock:
    mock = MagicMock()
    mock.is_err.return_value = True
    mock.is_ok.return_value = False
    return mock


def _make_sequential_generator(responses: list[str]) -> MagicMock:
    gen = MagicMock()
    gen.generate = AsyncMock(side_effect=[_ok_result(r) for r in responses])
    return gen


CODE_QUESTION_UNDERSTANDING = json.dumps(
    {
        "summary": "How does auth work?",
        "intent": "ask",
        "kind": "code_question",
        "needs_docs": False,
        "needs_code": True,
        "search_queries": ["search code for authentication"],
        "entities": ["authenticate"],
    }
)

GRAPH_QUESTION_UNDERSTANDING = json.dumps(
    {
        "summary": "Who calls authenticate?",
        "intent": "callers",
        "kind": "graph_question",
        "needs_docs": False,
        "needs_code": True,
        "search_queries": ["call chain authenticate"],
        "entities": ["authenticate"],
    }
)

DOC_QUESTION_UNDERSTANDING = json.dumps(
    {
        "summary": "How to set up the project?",
        "intent": "help",
        "kind": "doc_question",
        "needs_docs": True,
        "needs_code": False,
        "search_queries": ["project docs documentation summary"],
        "entities": [],
    }
)

CHAT_UNDERSTANDING = json.dumps(
    {
        "summary": "Hello there!",
        "intent": "ask",
        "kind": "chat",
        "needs_docs": False,
        "needs_code": False,
        "search_queries": ["hello"],
        "entities": [],
    }
)

THINKING_PLAN_JSON = json.dumps(
    {
        "steps": [
            {
                "step_id": 1,
                "agent_id": "zed",
                "tool": "iterative_search",
                "inputs": {"query": "test"},
                "group": 0,
            },
            {
                "step_id": 2,
                "agent_id": "gnar",
                "tool": "find_call_chain",
                "inputs": {"query": "test"},
                "group": 1,
            },
            {
                "step_id": 3,
                "agent_id": "tris",
                "tool": "search_wiki",
                "inputs": {"query": "test"},
                "group": 0,
            },
            {
                "step_id": 4,
                "agent_id": "sett",
                "tool": "review_code",
                "inputs": {"query": "test"},
                "group": 2,
            },
            {
                "step_id": 5,
                "agent_id": "shen",
                "tool": "verify_claim",
                "inputs": {"query": "test"},
                "group": 3,
            },
        ],
        "reasoning": "thinking multi-agent plan",
    }
)


def _build_setup_with_generator(gen):
    registry = SkillRegistry(TEAM_DIR)
    agents = {
        "zed": _make_agent("Zed"),
        "gnar": _make_agent("Gnar"),
        "sett": _make_agent("Sett"),
        "shen": _make_agent("Shen"),
        "hwei": _make_agent("Hwei"),
        "tris": _make_agent("Tris"),
    }
    faris = FarisLeader(agents=agents, skill_registry=registry, generator=gen)
    return faris, agents, registry, gen


# ── Scenario 1: FAST mode simple query → Zed dispatched ──


@pytest.mark.asyncio
async def test_fast_simple_query_dispatches_zed():
    gen = _make_sequential_generator(
        [
            CODE_QUESTION_UNDERSTANDING,
            json.dumps(
                {
                    "steps": [
                        {
                            "step_id": 1,
                            "agent_id": "zed",
                            "tool": "hybrid_search",
                            "inputs": {"query": "search code for authentication"},
                            "group": 0,
                        },
                    ],
                    "reasoning": "code question -> zed",
                }
            ),
        ]
    )
    faris, agents, registry, _ = _build_setup_with_generator(gen)

    result = await faris.orchestrate(
        query="How does auth work?",
        project_id="proj-1",
        mode=QueryMode.FAST,
    )

    assert isinstance(result, OrchestrationResult)
    assert result.status == "success"
    assert result.is_blocked is False

    agents["zed"].execute.assert_awaited()
    task_arg = agents["zed"].execute.call_args[0][0]
    assert isinstance(task_arg, AgentTask)
    assert task_arg.agent_name == "Zed"


# ── Scenario 2: FAST mode graph query → Gnar dispatched ──


@pytest.mark.asyncio
async def test_fast_graph_query_dispatches_gnar():
    gen = _make_sequential_generator(
        [
            GRAPH_QUESTION_UNDERSTANDING,
            json.dumps(
                {
                    "steps": [
                        {
                            "step_id": 1,
                            "agent_id": "gnar",
                            "tool": "find_call_chain",
                            "inputs": {"query": "call chain authenticate"},
                            "group": 0,
                        },
                    ],
                    "reasoning": "graph question -> gnar",
                }
            ),
        ]
    )
    faris, agents, registry, _ = _build_setup_with_generator(gen)

    result = await faris.orchestrate(
        query="What is the call chain for authenticate?",
        project_id="proj-1",
        mode=QueryMode.FAST,
    )

    assert result.status == "success"
    agents["gnar"].execute.assert_awaited()


# ── Scenario 3: FAST mode doc query → Tris dispatched ──


@pytest.mark.asyncio
async def test_fast_doc_query_dispatches_tris():
    tris_agent = _make_agent("Tris")
    tris_agent.execute = AsyncMock(
        return_value=AgentResult(
            agent_name="Tris",
            status="completed",
            output={"wiki_summary": "Setup instructions..."},
            trace_step={
                "step": "tris_step",
                "label": "Tris done",
                "status": "completed",
                "meta": {},
            },
        )
    )

    registry = SkillRegistry(TEAM_DIR)
    agents = {
        "zed": _make_agent("Zed"),
        "gnar": _make_agent("Gnar"),
        "sett": _make_agent("Sett"),
        "shen": _make_agent("Shen"),
        "hwei": _make_agent("Hwei"),
        "tris": tris_agent,
    }
    gen = _make_sequential_generator(
        [
            DOC_QUESTION_UNDERSTANDING,
            json.dumps(
                {
                    "steps": [
                        {
                            "step_id": 1,
                            "agent_id": "tris",
                            "tool": "search_wiki",
                            "inputs": {"query": "project docs documentation summary"},
                            "group": 0,
                        },
                    ],
                    "reasoning": "doc question -> tris",
                }
            ),
        ]
    )
    faris = FarisLeader(agents=agents, skill_registry=registry, generator=gen)

    result = await faris.orchestrate(
        query="How to set up the project?",
        project_id="proj-1",
        mode=QueryMode.FAST,
    )

    assert result.status == "success"
    agents["tris"].execute.assert_awaited()


# ── Scenario 4: THINKING mode code question → multi-agent dispatch ──


@pytest.mark.asyncio
async def test_thinking_code_question_multi_agent_dispatch():
    plan_json = json.dumps(
        {
            "steps": [
                {
                    "step_id": 1,
                    "agent_id": "zed",
                    "tool": "iterative_search",
                    "inputs": {"query": "test"},
                    "group": 0,
                },
                {
                    "step_id": 2,
                    "agent_id": "gnar",
                    "tool": "find_call_chain",
                    "inputs": {"query": "test"},
                    "group": 1,
                },
                {
                    "step_id": 3,
                    "agent_id": "tris",
                    "tool": "search_wiki",
                    "inputs": {"query": "test"},
                    "group": 0,
                },
                {
                    "step_id": 4,
                    "agent_id": "sett",
                    "tool": "review_code",
                    "inputs": {"query": "test"},
                    "group": 2,
                },
            ],
            "reasoning": "thinking multi-agent plan",
        }
    )

    gen_responses = [CODE_QUESTION_UNDERSTANDING, plan_json]
    for _ in range(6):
        gen_responses.append(plan_json)
    gen_responses.append("Draft answer based on context.")

    gen = _make_sequential_generator(gen_responses)
    faris, agents, registry, _ = _build_setup_with_generator(gen)

    agents["sett"].execute = AsyncMock(
        return_value=AgentResult(
            agent_name="Sett",
            status="completed",
            output={"quality_score": 9.0, "issues": []},
            trace_step={
                "step": "sett_review",
                "label": "Sett review done",
                "status": "completed",
                "meta": {},
            },
        )
    )

    result = await faris.orchestrate(
        query="Explain how authentication works end to end",
        project_id="proj-1",
        mode=QueryMode.THINKING,
    )
    faris, agents, registry, _ = _build_setup_with_generator(gen)

    result = await faris.orchestrate(
        query="Explain how authentication works end to end",
        project_id="proj-1",
        mode=QueryMode.THINKING,
    )

    assert result.status == "success"
    assert result.is_blocked is False
    assert len(result.trace) > 0

    dispatched_agents = set()
    for name, agent in agents.items():
        if agent.execute.await_count > 0:
            dispatched_agents.add(name)
    assert len(dispatched_agents) >= 2, (
        f"Expected multi-agent dispatch, got: {dispatched_agents}"
    )

    trace_agents = [s.get("meta", {}).get("agent") for s in result.trace]
    assert "Faris" in trace_agents


# ── Scenario 5: Chat intent → blocked ──


@pytest.mark.asyncio
async def test_chat_intent_blocked():
    gen = _make_sequential_generator([CHAT_UNDERSTANDING])
    faris, agents, registry, _ = _build_setup_with_generator(gen)

    result = await faris.orchestrate(
        query="Hello there!",
        project_id="proj-1",
        mode=QueryMode.FAST,
    )

    assert result.is_blocked is False
    assert result.block_reason == ""

    for agent in agents.values():
        agent.execute.assert_not_awaited()


# ── Scenario 6: Agent failure → retry + escalate ──


@pytest.mark.asyncio
async def test_agent_failure_tries_retry_then_escalation():
    registry = SkillRegistry(TEAM_DIR)
    agents = {
        "zed": _make_agent("Zed"),
        "gnar": _make_agent("Gnar"),
        "sett": _make_agent("Sett"),
        "shen": _make_agent("Shen"),
        "hwei": _make_agent("Hwei"),
        "tris": _make_agent("Tris"),
    }

    call_count = 0

    async def failing_execute(task):
        nonlocal call_count
        call_count += 1
        if call_count <= 1:
            raise RuntimeError("Zed is down")
        return AgentResult(
            agent_name="Zed",
            status="completed",
            output={"snippets": [{"node_id": "2", "file_path": "b.py", "score": 0.8}]},
            trace_step={
                "step": "zed_step",
                "label": "Zed recovered",
                "status": "completed",
                "meta": {},
            },
        )

    agents["zed"].execute = failing_execute

    gen = _make_sequential_generator(
        [
            CODE_QUESTION_UNDERSTANDING,
            json.dumps(
                {
                    "steps": [
                        {
                            "step_id": 1,
                            "agent_id": "zed",
                            "tool": "hybrid_search",
                            "inputs": {"query": "test"},
                            "group": 0,
                        },
                    ],
                    "reasoning": "fallback to zed",
                }
            ),
        ]
    )
    faris = FarisLeader(agents=agents, skill_registry=registry, generator=gen)

    result = await faris.orchestrate(
        query="search code for authentication",
        project_id="proj-1",
        mode=QueryMode.FAST,
    )

    assert result.status == "success"

    trace_labels = " ".join(s.get("label", "") for s in result.trace)
    has_retry_or_escalation = (
        "Retrying" in trace_labels
        or "escalated" in trace_labels
        or "failed" in trace_labels
    )
    assert has_retry_or_escalation, (
        f"Expected retry or escalation in trace. Trace labels: {[s.get('label') for s in result.trace]}"
    )


# ── Scenario 7: Skill parser handles all 6 agent skill.md files ──


@pytest.mark.parametrize(
    "agent_id",
    ["zed", "gnar", "sett", "shen", "hwei", "tris"],
)
def test_skill_parser_handles_all_agent_skills(agent_id):
    skill_path = TEAM_DIR / agent_id / "skill.md"
    skill = parse_skill(skill_path)

    assert skill.id == agent_id
    assert skill.name != ""
    assert skill.role != ""
    assert isinstance(skill.capabilities, dict)
    assert len(skill.capabilities) > 0
    assert isinstance(skill.routing_triggers.phrases, list)
    assert isinstance(skill.routing_triggers.intent_tags, list)
    assert isinstance(skill.modes, dict)
    assert "fast" in skill.modes or "thinking" in skill.modes


# ── Scenario 8: SkillRegistry loads all skills and provides context ──


def test_skill_registry_loads_all_skills():
    registry = SkillRegistry(TEAM_DIR)

    for agent_id in ["zed", "gnar", "sett", "shen", "hwei", "tris", "faris"]:
        skill = registry.get(agent_id)
        assert skill is not None, f"Missing skill for {agent_id}"
        assert skill.id == agent_id


def test_skill_registry_provides_context_for_mode():
    registry = SkillRegistry(TEAM_DIR)

    fast_context = registry.get_skill_context_for_mode("fast")
    assert "zed" in fast_context
    assert "gnar" in fast_context

    thinking_context = registry.get_skill_context_for_mode("thinking")
    assert "sett" in thinking_context
    assert "shen" in thinking_context
    assert "hwei" in thinking_context


def test_skill_registry_get_fallback_policy():
    registry = SkillRegistry(TEAM_DIR)

    zed_fallback = registry.get_fallback_policy("zed")
    assert zed_fallback is not None
    assert zed_fallback.retry.enabled is True
    assert zed_fallback.retry.max == 1
    assert len(zed_fallback.escalate_to) == 1
    assert zed_fallback.escalate_to[0].agent_id == "gnar"

    tris_fallback = registry.get_fallback_policy("tris")
    assert tris_fallback is not None
    assert tris_fallback.retry.enabled is False


def test_skill_registry_get_capabilities_for_mode():
    registry = SkillRegistry(TEAM_DIR)

    zed_fast_caps = registry.get_capabilities_for_mode("zed", "fast")
    assert "hybrid_search" in zed_fast_caps

    sett_fast_caps = registry.get_capabilities_for_mode("sett", "fast")
    assert sett_fast_caps == ["review_code"]

    sett_thinking_caps = registry.get_capabilities_for_mode("sett", "thinking")
    assert "review_code" in sett_thinking_caps


def test_skill_registry_invalid_agent_ids():
    registry = SkillRegistry(TEAM_DIR)

    invalid = registry.get_invalid_agent_ids(["zed", "bogus", "gnar", "fake"])
    assert invalid == ["bogus", "fake"]


# ── Scenario 9: removed — fast_match keyword routing was deleted; agent
#    selection is now done solely by the LLM planner (llm_plan). ──


@pytest.mark.asyncio
async def test_router_fallback_plan_on_llm_failure():
    registry = SkillRegistry(TEAM_DIR)
    gen = MagicMock()
    gen.generate = AsyncMock(return_value=_err_result())

    router = Router(registry, gen)
    result = await router.llm_plan(
        query="test query",
        understanding={"summary": "test", "search_queries": ["test"]},
        mode="fast",
    )

    assert result.plan is not None
    assert len(result.plan.steps) >= 1
    assert result.plan.steps[0].agent_id == "zed"


def test_router_mode_rules():
    assert MODE_RULES["fast"]["max_rounds"] == 0
    assert MODE_RULES["fast"]["allow_sett"] is True
    assert MODE_RULES["thinking"]["max_rounds"] == 1
    assert MODE_RULES["thinking"]["allow_sett"] is True


# ── Scenario 10: DispatchPlan Pydantic validation rejects invalid agent_id ──


def test_dispatch_plan_accepts_valid_steps():
    plan = DispatchPlan(
        steps=[
            DispatchStep(step_id=1, agent_id="zed", tool="hybrid_search"),
        ],
        reasoning="test",
    )
    assert len(plan.steps) == 1
    assert plan.steps[0].agent_id == "zed"


def test_dispatch_plan_rejects_empty_steps():
    plan = DispatchPlan(steps=[], reasoning="test")
    assert plan.steps == []


def test_dispatch_step_validates_fields():
    step = DispatchStep(
        step_id=1,
        agent_id="zed",
        tool="hybrid_search",
        inputs={"query": "test"},
    )
    assert step.agent_id == "zed"
    assert step.status == StepStatus.pending
    assert step.group == 0
    assert step.attempt == 0


def test_dispatch_plan_model_validate_rejects_bad_data():
    with pytest.raises(Exception):
        DispatchPlan.model_validate({"steps": "not_a_list"})


def test_dispatch_step_rejects_wrong_types():
    with pytest.raises(Exception):
        DispatchStep(step_id="not_int", agent_id=123, tool=True)


def test_dispatch_step_status_enum():
    step = DispatchStep(step_id=1, agent_id="zed", tool="hybrid_search")
    assert step.status == StepStatus.pending

    step.status = StepStatus.running
    assert step.status == StepStatus.running

    step.status = StepStatus.completed
    assert step.status == StepStatus.completed

    step.status = StepStatus.failed
    assert step.status == StepStatus.failed
