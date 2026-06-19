import json
import logging

from src.adapters.enles_wiki.agents.team.utils import (
    format_snippets,
    parse_json_response,
)
from src.adapters.enles_wiki.agents.team.sett.prompts import SETT_REVIEW_PROMPT

logger = logging.getLogger(__name__)


class SettTools:
    """Code review tools used by the Sett agent for quality assessment."""

    CAPABILITY_MAP = {
        "review_code": "review_code",
        "score_quality": "score_quality",
    }

    def __init__(self, generator):
        self._generator = generator

    async def review_code(
        self, snippets: list[dict], graph_context: dict | str
    ) -> dict:
        """Review code snippets for quality issues, patterns, and recommendations.

        Args:
            snippets: List of snippet dicts with file_path and code_text keys.
            graph_context: Graph context as dict or string.

        Returns:
            Dict with quality_score, issues, patterns, recommendations,
            missing_agents, and replan_hint keys.
        """
        code_snippets = format_snippets(snippets)
        graph_ctx_str = (
            json.dumps(graph_context, indent=2)
            if isinstance(graph_context, dict)
            else str(graph_context)
        )

        prompt = SETT_REVIEW_PROMPT.format(
            code_snippets=code_snippets,
            graph_context=graph_ctx_str,
        )

        result = await self._generator.generate(
            query=prompt,
            name="plan",
            profile_name="thinking",
        )

        if result.is_err():
            return {
                "quality_score": 0.0,
                "issues": [],
                "patterns": [],
                "recommendations": [],
                "missing_agents": [],
                "replan_hint": {},
                "error": str(result.err_value),
            }

        raw = result.ok_value
        parsed = parse_json_response(
            raw,
            fallback={
                "quality_score": 0.0,
                "issues": [],
                "patterns": [],
                "recommendations": [],
                "missing_agents": [],
                "replan_hint": {},
            },
        )

        return {
            "quality_score": parsed.get("quality_score", 0.0),
            "issues": parsed.get("issues", []),
            "patterns": parsed.get("patterns", []),
            "recommendations": parsed.get("recommendations", []),
            "missing_agents": parsed.get("missing_agents", []),
            "replan_hint": parsed.get("replan_hint", {}),
        }

    async def score_quality(self, snippets: list[dict]) -> dict:
        """Score code quality without full review.

        Args:
            snippets: List of snippet dicts with file_path and code_text keys.

        Returns:
            Dict with quality_score key only.
        """
        full = await self.review_code(snippets, graph_context={})
        return {"quality_score": full.get("quality_score", 0.0)}
