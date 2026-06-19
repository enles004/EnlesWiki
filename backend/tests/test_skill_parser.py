import pytest
from pathlib import Path
import tempfile
import os

from src.adapters.enles_wiki.agents.team._base.skill_parser import (
    parse_skill,
    SkillDefinition,
    RoutingTriggers,
    CapabilityDef,
    RetryPolicy,
    EscalationTarget,
    FallbackDef,
)


@pytest.fixture
def sample_skill_file(tmp_path):
    skill_dir = tmp_path / "zed"
    skill_dir.mkdir()
    skill_file = skill_dir / "skill.md"
    skill_file.write_text(
        """---
id: zed
name: Zed
role: Code Retrieval Specialist
version: "1.0.0"
owner: retrieval
description: "Test description"
priority: 10
routing:
  triggers:
    phrases:
      - "search code"
      - "find implementation"
    intent_tags:
      - code_search
      - code_lookup
capabilities:
  hybrid_search:
    tool: hybrid_search
    description: "Hybrid search"
    inputs: [query, project_id, top_k]
  symbol_lookup:
    tool: symbol_lookup
    description: "Symbol lookup"
    inputs: [symbol_name, project_id]
modes:
  fast: [hybrid_search, symbol_lookup]
  thinking: [hybrid_search, symbol_lookup]
inputs:
  query:
    type: string
    required: true
outputs:
  code_chunks:
    type: array
fallback:
  on_failure: return_empty
  retry:
    enabled: true
    max: 1
    backoff_ms: 0
  escalate_to:
    - agent_id: gnar
      strategy: locate_symbol_then_retry
examples:
  - mode: fast
    query: "test query"
    tools_expected: [hybrid_search]
---
# Zed System Prompt
You are Zed.
"""
    )
    return skill_file


def test_parse_skill_basic_fields(sample_skill_file):
    skill = parse_skill(sample_skill_file)
    assert skill.id == "zed"
    assert skill.name == "Zed"
    assert skill.role == "Code Retrieval Specialist"
    assert skill.version == "1.0.0"
    assert skill.owner == "retrieval"
    assert skill.priority == 10


def test_parse_skill_routing_triggers(sample_skill_file):
    skill = parse_skill(sample_skill_file)
    assert isinstance(skill.routing_triggers, RoutingTriggers)
    assert "search code" in skill.routing_triggers.phrases
    assert "code_search" in skill.routing_triggers.intent_tags


def test_parse_skill_capabilities(sample_skill_file):
    skill = parse_skill(sample_skill_file)
    assert "hybrid_search" in skill.capabilities
    cap = skill.capabilities["hybrid_search"]
    assert isinstance(cap, CapabilityDef)
    assert cap.tool == "hybrid_search"
    assert cap.inputs == ["query", "project_id", "top_k"]


def test_parse_skill_modes(sample_skill_file):
    skill = parse_skill(sample_skill_file)
    assert skill.modes["fast"] == ["hybrid_search", "symbol_lookup"]


def test_parse_skill_fallback(sample_skill_file):
    skill = parse_skill(sample_skill_file)
    assert isinstance(skill.fallback, FallbackDef)
    assert skill.fallback.on_failure == "return_empty"
    assert skill.fallback.retry.enabled is True
    assert skill.fallback.retry.max == 1
    assert len(skill.fallback.escalate_to) == 1
    esc = skill.fallback.escalate_to[0]
    assert isinstance(esc, EscalationTarget)
    assert esc.agent_id == "gnar"
    assert esc.strategy == "locate_symbol_then_retry"


def test_parse_skill_system_prompt(sample_skill_file):
    skill = parse_skill(sample_skill_file)
    assert "You are Zed." in skill.system_prompt


def test_parse_skill_examples(sample_skill_file):
    skill = parse_skill(sample_skill_file)
    assert len(skill.examples) == 1
    assert skill.examples[0]["mode"] == "fast"


def test_parse_skill_id_mismatch(tmp_path):
    skill_dir = tmp_path / "gnar"
    skill_dir.mkdir()
    skill_file = skill_dir / "skill.md"
    skill_file.write_text(
        """---
id: wrong_id
name: Wrong
role: Test
version: "1.0.0"
owner: test
description: "mismatch"
---
Body
"""
    )
    with pytest.raises(ValueError, match="does not match folder name"):
        parse_skill(skill_file)


def test_parse_skill_missing_frontmatter(tmp_path):
    skill_dir = tmp_path / "zed"
    skill_dir.mkdir()
    skill_file = skill_dir / "skill.md"
    skill_file.write_text("No frontmatter here")
    with pytest.raises(ValueError, match="must start with"):
        parse_skill(skill_file)


def test_parse_skill_missing_closing_delimiter(tmp_path):
    skill_dir = tmp_path / "zed"
    skill_dir.mkdir()
    skill_file = skill_dir / "skill.md"
    skill_file.write_text("---\nid: zed\nname: Zed\n")
    with pytest.raises(ValueError, match="missing closing"):
        parse_skill(skill_file)
