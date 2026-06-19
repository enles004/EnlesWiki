import pytest
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.adapters.enles_wiki.agents.team.faris.agent import (
    FarisLeader,
    QueryUnderstanding,
)
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult


class MockAgent(SubAgent):
    name = "Mock"
    role = "Mock"
    description = "Mock"

    async def execute(self, task: AgentTask) -> AgentResult:
        return AgentResult(
            agent_name="Mock",
            status="success",
            output={"snippets": []},
            trace_step={
                "step": "mock",
                "label": "mock",
                "status": "completed",
                "meta": {},
            },
        )


def _make_skill_registry():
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
    phrases: ["search code"]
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


@pytest.fixture
def skill_registry():
    return next(_make_skill_registry())


def _make_faris(skill_registry):
    mock = MockAgent()
    gen = MagicMock()
    return FarisLeader(
        agents={"zed": mock, "shen": mock, "gnar": mock, "sett": mock},
        skill_registry=skill_registry,
        generator=gen,
    )


@pytest.fixture
def faris(skill_registry):
    return _make_faris(skill_registry)


class TestQueryUnderstanding:
    def test_default_kind_is_code_question(self):
        u = QueryUnderstanding()
        assert u.kind == "code_question"

    def test_kind_can_be_chat(self):
        u = QueryUnderstanding(kind="chat")
        assert u.kind == "chat"

    def test_kind_can_be_graph_question(self):
        u = QueryUnderstanding(kind="graph_question")
        assert u.kind == "graph_question"

    def test_kind_can_be_doc_question(self):
        u = QueryUnderstanding(kind="doc_question")
        assert u.kind == "doc_question"

    def test_default_intent_is_ask(self):
        u = QueryUnderstanding()
        assert u.intent == "ask"
