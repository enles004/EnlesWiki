import pytest
from pathlib import Path

from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team._base.skill_parser import SkillDefinition


@pytest.fixture
def skill_dir(tmp_path):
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
    inputs: [query]
modes:
  fast: [hybrid_search]
  thinking: [hybrid_search]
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
description: "Graph analysis"
priority: 20
routing:
  triggers:
    phrases: ["call chain"]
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
    return tmp_path


def test_registry_loads_all_skills(skill_dir):
    registry = SkillRegistry(skill_dir)
    assert len(registry.all_skills()) == 2


def test_registry_get_by_id(skill_dir):
    registry = SkillRegistry(skill_dir)
    zed = registry.get("zed")
    assert zed is not None
    assert zed.name == "Zed"
    assert registry.get("nonexistent") is None


def test_registry_get_skill_context_for_mode(skill_dir):
    registry = SkillRegistry(skill_dir)
    context = registry.get_skill_context_for_mode("fast")
    assert "zed" in context
    assert "gnar" in context
    assert "hybrid_search" in context
    assert "find_call_chain" in context


def test_registry_get_fallback_policy(skill_dir):
    registry = SkillRegistry(skill_dir)
    fb = registry.get_fallback_policy("zed")
    assert fb is not None
    assert fb.on_failure == "return_empty"


def test_registry_get_invalid_agent_ids(skill_dir):
    registry = SkillRegistry(skill_dir)
    invalid = registry.get_invalid_agent_ids(["zed", "bogus", "gnar", "fake"])
    assert set(invalid) == {"bogus", "fake"}


def test_registry_skips_malformed_skill(tmp_path):
    bad_dir = tmp_path / "broken"
    bad_dir.mkdir()
    (bad_dir / "skill.md").write_text("not valid yaml ---")
    zed_dir = tmp_path / "zed"
    zed_dir.mkdir()
    (zed_dir / "skill.md").write_text(
        """---
id: zed
name: Zed
role: Test
version: "1.0.0"
owner: test
description: "test"
---
Prompt
"""
    )
    registry = SkillRegistry(tmp_path)
    assert len(registry.all_skills()) == 1
