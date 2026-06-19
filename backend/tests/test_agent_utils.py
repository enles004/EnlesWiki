import pytest
import time

from src.adapters.enles_wiki.agents.team.utils import (
    build_trace_step,
    format_snippets,
    parse_json_response,
)


def test_build_trace_step_basic():
    step = build_trace_step(
        agent_name="Zed",
        action="retrieving",
        label="Zed is searching code...",
        status="completed",
        queries=3,
        results=5,
    )
    assert step["step"] == "zed_retrieving"
    assert step["label"] == "Zed is searching code..."
    assert step["status"] == "completed"
    assert step["meta"]["agent"] == "Zed"
    assert step["meta"]["queries"] == 3
    assert step["meta"]["results"] == 5
    assert "timestamp" in step


def test_build_trace_step_lowercases_agent_name():
    step = build_trace_step(
        agent_name="Faris",
        action="planning",
        label="Planning...",
        status="completed",
    )
    assert step["step"] == "faris_planning"


def test_format_snippets_empty():
    result = format_snippets([])
    assert result == "No code snippets provided."


def test_format_snippets_with_data():
    snippets = [
        {
            "file_path": "src/main.py",
            "line_range": "10-20",
            "code_text": "def hello():\n    pass",
        }
    ]
    result = format_snippets(snippets)
    assert "src/main.py" in result
    assert "10-20" in result
    assert "def hello()" in result


def test_parse_json_response_valid():
    raw = '{"quality_score": 8.0, "issues": []}'
    result = parse_json_response(raw)
    assert result["quality_score"] == 8.0
    assert result["issues"] == []


def test_parse_json_response_with_code_block():
    raw = '```json\n{"claims": [], "summary": "ok"}\n```'
    result = parse_json_response(raw, fallback={"claims": [], "summary": ""})
    assert result["summary"] == "ok"


def test_parse_json_response_invalid_returns_fallback():
    raw = "not json at all"
    fallback = {"quality_score": 0.0, "issues": []}
    result = parse_json_response(raw, fallback=fallback)
    assert result == fallback


from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult


class _DummyAgent(SubAgent):
    name = "TestBot"
    role = "Test Specialist"
    description = "A test agent for unit testing"

    async def execute(self, task: AgentTask) -> AgentResult:
        return AgentResult(agent_name=self.name)


def test_subagent_describe():
    agent = _DummyAgent()
    desc = agent.describe()
    assert desc["name"] == "TestBot"
    assert desc["role"] == "Test Specialist"
    assert desc["description"] == "A test agent for unit testing"


def test_subagent_default_fields():
    agent = _DummyAgent()
    assert agent.name == "TestBot"
    assert agent.role == "Test Specialist"
    assert agent.description == "A test agent for unit testing"
