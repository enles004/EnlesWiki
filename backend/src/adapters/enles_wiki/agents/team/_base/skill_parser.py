from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class RoutingTriggers:
    phrases: list[str] = field(default_factory=list)
    intent_tags: list[str] = field(default_factory=list)


@dataclass
class CapabilityDef:
    tool: str = ""
    description: str = ""
    inputs: list[str] = field(default_factory=list)


@dataclass
class RetryPolicy:
    enabled: bool = False
    max: int = 0
    backoff_ms: int = 0


@dataclass
class EscalationTarget:
    agent_id: str = ""
    strategy: str = ""


@dataclass
class FallbackDef:
    on_failure: str = "return_empty"
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    escalate_to: list[EscalationTarget] = field(default_factory=list)


@dataclass
class SkillDefinition:
    id: str = ""
    name: str = ""
    role: str = ""
    version: str = ""
    owner: str = ""
    description: str = ""
    priority: int = 50
    routing_triggers: RoutingTriggers = field(default_factory=RoutingTriggers)
    capabilities: dict[str, CapabilityDef] = field(default_factory=dict)
    modes: dict[str, list[str]] = field(default_factory=dict)
    inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)
    fallback: FallbackDef = field(default_factory=FallbackDef)
    examples: list[dict[str, Any]] = field(default_factory=list)
    system_prompt: str = ""


def parse_skill(skill_path: Path) -> SkillDefinition:
    """Parse a skill.md file with YAML frontmatter into a SkillDefinition.

    Validates that the file starts with '---', has a closing '---',
    and that the id field matches the parent folder name.
    """
    raw = skill_path.read_text(encoding="utf-8")

    if not raw.startswith("---\n") and not raw.startswith("---\r\n"):
        raise ValueError(f"Invalid skill.md: must start with '---'. File: {skill_path}")

    first_delim_end = raw.index("\n") + 1

    second_delim = "\n---\n"
    second_idx = raw.find(second_delim, first_delim_end)
    if second_idx == -1:
        second_delim = "\r\n---\r\n"
        second_idx = raw.find(second_delim, first_delim_end)
    if second_idx == -1:
        raise ValueError(f"Invalid skill.md: missing closing '---'. File: {skill_path}")

    yaml_block = raw[first_delim_end:second_idx]
    body_start = second_idx + len(second_delim)
    system_prompt = raw[body_start:].strip()

    metadata = yaml.safe_load(yaml_block)

    routing = metadata.pop("routing", {})
    triggers_raw = routing.get("triggers", {})
    routing_triggers = RoutingTriggers(
        phrases=triggers_raw.get("phrases", []),
        intent_tags=triggers_raw.get("intent_tags", []),
    )

    capabilities = {}
    for cap_name, cap_def in metadata.pop("capabilities", {}).items():
        capabilities[cap_name] = CapabilityDef(
            tool=cap_def["tool"],
            description=cap_def.get("description", ""),
            inputs=cap_def.get("inputs", []),
        )

    fallback_raw = metadata.pop("fallback", {})
    retry_raw = fallback_raw.get("retry", {})
    escalate_raw = fallback_raw.get("escalate_to", [])
    escalate_targets = [
        EscalationTarget(
            agent_id=e.get("agent_id", ""),
            strategy=e.get("strategy", ""),
        )
        for e in escalate_raw
    ]
    fallback = FallbackDef(
        on_failure=fallback_raw.get("on_failure", "return_empty"),
        retry=RetryPolicy(
            enabled=retry_raw.get("enabled", False),
            max=retry_raw.get("max", 0),
            backoff_ms=retry_raw.get("backoff_ms", 0),
        ),
        escalate_to=escalate_targets,
    )

    skill_id = metadata.pop("id", "")
    expected_id = skill_path.parent.name
    if skill_id != expected_id:
        raise ValueError(
            f"skill.md id='{skill_id}' does not match folder name='{expected_id}'. "
            f"File: {skill_path}"
        )

    return SkillDefinition(
        id=skill_id,
        name=metadata.pop("name", ""),
        role=metadata.pop("role", ""),
        version=str(metadata.pop("version", "0.0.0")),
        owner=metadata.pop("owner", ""),
        description=metadata.pop("description", ""),
        priority=metadata.pop("priority", 50),
        routing_triggers=routing_triggers,
        capabilities=capabilities,
        modes=metadata.pop("modes", {}),
        inputs=metadata.pop("inputs", {}),
        outputs=metadata.pop("outputs", {}),
        fallback=fallback,
        examples=metadata.pop("examples", []),
        system_prompt=system_prompt,
    )
