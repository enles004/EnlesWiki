import logging
from pathlib import Path
from typing import Optional

from src.adapters.enles_wiki.agents.team._base.skill_parser import (
    FallbackDef,
    SkillDefinition,
    parse_skill,
)

logger = logging.getLogger(__name__)


class SkillRegistry:
    """Loads and provides access to all agent skill definitions from skill.md files."""

    def __init__(self, skill_dir: Path):
        self._skills: dict[str, SkillDefinition] = {}
        self._load_all(skill_dir)

    def _load_all(self, skill_dir: Path):
        """Parse all skill.md files under skill_dir/*/skill.md."""
        for skill_path in skill_dir.glob("*/skill.md"):
            try:
                skill = parse_skill(skill_path)
                self._skills[skill.id] = skill
            except Exception as e:
                logger.warning("Failed to parse skill %s: %s", skill_path, e)

    def get(self, agent_id: str) -> Optional[SkillDefinition]:
        """Return the skill definition for the given agent_id, or None."""
        return self._skills.get(agent_id)

    def all_skills(self) -> list[SkillDefinition]:
        """Return all loaded skill definitions."""
        return list(self._skills.values())

    def get_skill_context_for_mode(self, mode: str) -> str:
        """Return a compact LLM-readable summary of agents available for the given mode."""
        mode_caps = "fast" if mode == "fast" else "thinking"
        lines = []
        for skill in self._skills.values():
            caps = skill.modes.get(mode_caps, [])
            if not caps:
                continue
            cap_defs = [skill.capabilities[c] for c in caps if c in skill.capabilities]
            cap_summary = ", ".join(
                f"{c.tool}({', '.join(c.inputs)})" for c in cap_defs
            )
            tags = ", ".join(skill.routing_triggers.intent_tags)
            lines.append(
                f"- {skill.id}: role={skill.role}, tools=[{cap_summary}], tags=[{tags}]"
            )
        return "\n".join(lines)

    def get_fallback_policy(self, agent_id: str) -> Optional[FallbackDef]:
        """Return the fallback policy for the given agent, or None."""
        skill = self._skills.get(agent_id)
        if skill:
            return skill.fallback
        return None

    def get_capabilities_for_mode(self, agent_id: str, mode: str) -> list[str]:
        """Return capability keys available to an agent in the given mode."""
        skill = self._skills.get(agent_id)
        if not skill:
            return []
        mode_caps = "fast" if mode == "fast" else "thinking"
        return skill.modes.get(mode_caps, [])

    def get_invalid_agent_ids(self, agent_ids: list[str]) -> list[str]:
        """Return the subset of agent_ids that are not in the registry."""
        valid = set(self._skills.keys())
        return [a for a in agent_ids if a not in valid]
