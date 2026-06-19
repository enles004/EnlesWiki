import json
import logging
from dataclasses import dataclass
from typing import Optional

from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team._base.dispatch_plan import (
    DispatchPlan,
    DispatchStep,
)
from src.adapters.enles_wiki.agents.team.utils import parse_json_response

logger = logging.getLogger(__name__)

MODE_RULES = {
    "fast": {
        "max_rounds": 0,
        "allow_sett": True,
        "allow_shen": True,
        "allow_hwei": True,   # re-enable
        "allow_zoe": True,
        "plan_max_steps": 5,
    },
    "thinking": {
        "max_rounds": 1,
        "allow_sett": True,
        "allow_shen": True,
        "allow_hwei": True,   # re-enable
        "allow_zoe": True,
        "plan_max_steps": 8,
    },
}


@dataclass
class RoutingResult:
    agent_ids: list[str]
    confidence: float
    method: str
    plan: Optional[DispatchPlan] = None


class Router:
    """LLM-driven agent routing: llm_plan picks the agents, replan refines on
    eval feedback, and _fallback_plan is the deterministic safety net used only
    when no generator is available or the LLM plan fails validation."""

    def __init__(self, skill_registry: SkillRegistry, generator=None):
        self._registry = skill_registry
        self._generator = generator


    def plan_prompt_rules(self, mode: str) -> dict:
        """Skill context and per-mode rule strings shared by planning prompts.

        Used by both the standalone routing prompt and Faris's combined
        understand-and-plan prompt so the constraints stay in one place.
        """
        rules = MODE_RULES.get(mode, MODE_RULES["fast"])

        sett_rule = (
            '- "sett" may be included for quality review'
            if rules["allow_sett"]
            else '- Do NOT include "sett" in steps'
        )
        hwei_rule = (
            '- Include a "hwei" step (in a LATER group than retrieval, since it '
            'needs the retrieved snippets) when the user asks to draw / vẽ / '
            'visualize / diagram / sơ đồ / flowchart something, OR when '
            'understanding.needs_diagram is true. Otherwise do NOT include "hwei".'
            if rules["allow_hwei"]
            else '- Do NOT include "hwei" in steps'
        )
        zoe_rule = (
            '- "zoe" may share a group with zed/tris/gnar.\n'
            '- Consider including a "zoe" step when the query requires external information outside the local codebase. '
            'For example: checking the latest library versions (use tool "check_registry_versions"), '
            'fact-checking claims (use "fact_check"), or searching the web/docs (use "web_search").'
            if rules.get("allow_zoe", True)
            else '- Do NOT include "zoe" in steps'
        )

        return {
            "skill_context": self._registry.get_skill_context_for_mode(mode),
            "max_steps": rules["plan_max_steps"],
            "sett_rule": sett_rule,
            "hwei_rule": hwei_rule,
            "zoe_rule": zoe_rule,
        }

    def build_plan_from_dict(
        self, data: dict, understanding: dict, mode: str
    ) -> DispatchPlan:
        """Validate an already-parsed plan dict; deterministic fallback on failure."""
        try:
            plan = DispatchPlan.model_validate(data)
        except Exception as e:
            logger.warning("Failed to parse dispatch plan: %s", e)
            return self._fallback_plan(understanding, mode)
        valid_ids = {skill.id for skill in self._registry.all_skills()}
        errors = plan.validate_agent_ids(valid_ids)
        if errors:
            logger.warning("Plan validation failed: %s", errors)
            return self._fallback_plan(understanding, mode)
        return self._coalesce_retrieval_groups(plan)

    def fallback_plan(self, understanding: dict, mode: str) -> DispatchPlan:
        """Public deterministic fallback (zed + tris for thinking mode)."""
        return self._fallback_plan(understanding, mode)

    async def llm_plan(
        self,
        query: str,
        understanding: dict,
        mode: str,
        round_context: str = "",
    ) -> RoutingResult:
        """Layer 2: generate dispatch plan via LLM using skill context. Falls back to deterministic plan on failure."""
        if not self._generator:
            plan = self._fallback_plan(understanding, mode)
            return RoutingResult(
                agent_ids=[s.agent_id for s in plan.steps],
                confidence=0.9,
                method="llm_plan",
                plan=plan,
            )

        from src.adapters.enles_wiki.agents.team._base.prompts.routing_plan_prompt import (
            ROUTING_PLAN_PROMPT,
        )

        prompt = ROUTING_PLAN_PROMPT.format(
            query=query,
            understanding=json.dumps(understanding, ensure_ascii=False, indent=2),
            mode=mode,
            round_context=round_context,
            **self.plan_prompt_rules(mode),
        )

        result = await self._generator.generate(
            query=prompt, name="plan", profile_name="planner"
        )

        if result.is_ok():
            plan = self._parse_plan(result.ok_value)
            valid_ids = {skill.id for skill in self._registry.all_skills()}
            errors = plan.validate_agent_ids(valid_ids)
            if errors:
                logger.warning("LLM plan validation failed: %s", errors)
                plan = self._fallback_plan(understanding, mode)
        else:
            plan = self._fallback_plan(understanding, mode)

        return RoutingResult(
            agent_ids=[s.agent_id for s in plan.steps],
            confidence=0.9,
            method="llm_plan",
            plan=plan,
        )

    async def replan(
        self,
        understanding: dict,
        review: dict,
        round_num: int,
        mode: str,
        previous_plan: DispatchPlan,
        highlights: dict,
    ) -> RoutingResult:
        """Layer 3: re-plan based on evaluation feedback, including previous plan and collected highlights."""
        issues = review.get("issues", [])
        issue_strs = [f"- [{i.get('severity')}] {i.get('detail')}" for i in issues[:5]]

        prev_plan_str = json.dumps(
            [s.model_dump() for s in previous_plan.steps],
            indent=2,
            ensure_ascii=False,
        )
        highlights_str = json.dumps(highlights, ensure_ascii=False)

        round_context = (
            f"## Round {round_num} Results\n"
            f"Quality: {review.get('quality_score', 0)}/10\n"
            f"Issues:\n" + "\n".join(issue_strs) + "\n"
            f"Missing agents: {review.get('missing_agents', [])}\n"
            f"Replan hint: {json.dumps(review.get('replan_hint', {}))}\n\n"
            f"## Previous Plan\n{prev_plan_str}\n\n"
            f"## Collected Highlights\n{highlights_str}"
        )

        return await self.llm_plan(
            query=understanding.get("summary", ""),
            understanding=understanding,
            mode=mode,
            round_context=round_context,
        )

    def _parse_plan(self, raw: str) -> DispatchPlan:
        """Parse LLM output into DispatchPlan, falling back on validation failure."""
        data = parse_json_response(raw, fallback={"steps": []})
        try:
            plan = DispatchPlan.model_validate(data)
        except Exception as e:
            logger.warning("Failed to parse dispatch plan: %s", e)
            plan = self._fallback_plan({"summary": "", "search_queries": []}, "fast")
        plan = self._coalesce_retrieval_groups(plan)
        return plan

    def _coalesce_retrieval_groups(self, plan: DispatchPlan) -> DispatchPlan:
        """Đưa zed/tris/gnar vào cùng group nhỏ nhất nếu chúng đều có trong plan."""
        retrieval_agents = {"zed", "tris", "gnar", "zoe"}
        retrieval_steps = [s for s in plan.steps if s.agent_id in retrieval_agents]
        if len(retrieval_steps) <= 1:
            return plan
        target_group = min(s.group for s in retrieval_steps)
        for step in plan.steps:
            if step.agent_id in retrieval_agents:
                step.group = target_group
        return plan

    def _fallback_plan(self, understanding: dict, mode: str) -> DispatchPlan:
        """Safe default plan when LLM routing fails. Always includes zed + tris for thinking mode."""
        queries = understanding.get(
            "search_queries", [understanding.get("summary", "")]
        )
        top_k = 10 if mode == "thinking" else 5
        steps = [
            DispatchStep(
                step_id=1,
                agent_id="zed",
                tool="hybrid_search",
                inputs={"queries": queries[:3], "top_k": top_k},
                group=0,
                success_criteria="At least 3 relevant code chunks found",
            ),
        ]
        if mode == "thinking":
            steps.append(
                DispatchStep(
                    step_id=2,
                    agent_id="tris",
                    tool="search_wiki",
                    inputs={"query": queries[0] if queries else ""},
                    group=0,
                    success_criteria="Wiki summary or empty",
                )
            )
        return DispatchPlan(steps=steps, reasoning="fallback plan")
