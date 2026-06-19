import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.schemas import SettOutput
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step, emit_progress
from src.adapters.enles_wiki.agents.team.sett.tools import SettTools

logger = logging.getLogger(__name__)


class SettCodeReviewer(SubAgent):
    """Code review specialist that assesses code quality, identifies issues,
    detects patterns, and provides recommendations.

    Supports capability-based dispatch via task.context["tool"] or falls back
    to full review_code pipeline. Never runs in FAST mode.

    Extended output includes missing_agents and replan_hint fields to support
    pipeline re-planning when the review reveals gaps.
    """

    name = "Sett"
    role = "Code Review Specialist"
    description = (
        "Reviews code snippets for quality, issues, patterns, and recommendations"
    )

    CAPABILITY_MAP = {
        "review_code": "review_code",
        "score_quality": "score_quality",
    }

    def __init__(self, generator):
        self._tools = SettTools(generator=generator)

    async def execute(self, task: AgentTask) -> AgentResult:
        """Execute a code review task using capability dispatch or full review.

        Args:
            task: The agent task containing query, context with snippets
                and graph_context, and project_id.

        Returns:
            AgentResult with quality_score, issues, patterns, recommendations,
            missing_agents, and replan_hint in output.
        """
        snippets = task.context.get("snippets", [])
        graph_context = task.context.get("graph_context", {})
        tool_name = task.context.get("tool")

        if tool_name and tool_name in self.CAPABILITY_MAP:
            return await self._dispatch_tool(tool_name, snippets, graph_context)

        try:
            await emit_progress(
                task, f"Analyzing quality of {len(snippets)} snippets..."
            )
            parsed = await self._tools.review_code(snippets, graph_context)

            if "error" in parsed:
                return AgentResult(
                    agent_name=self.name,
                    status="failed",
                    output={"error": parsed["error"]},
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="reviewing",
                        label="Code quality review failed",
                        status="failed",
                        error=parsed["error"],
                    ),
                )

            quality_score = parsed.get("quality_score", 0.0)
            issues = parsed.get("issues", [])
            patterns = parsed.get("patterns", [])
            recommendations = parsed.get("recommendations", [])
            missing_agents = parsed.get("missing_agents", [])
            replan_hint = parsed.get("replan_hint", {})

            output = SettOutput(
                quality_score=quality_score,
                issues=issues,
                patterns=patterns,
                recommendations=recommendations,
                missing_agents=missing_agents,
                replan_hint=str(replan_hint) if replan_hint else None,
            )

            status = "success"
            followup_requests: list[dict] = []
            if quality_score < 5:
                status = "need_more"
                followup_requests.append(
                    {
                        "agent": "Zed",
                        "reason": "Low quality score requires additional context for deeper analysis",
                    }
                )

            trace_step = build_trace_step(
                agent_name=self.name,
                action="reviewing",
                label=f"Reviewing code quality... (score: {quality_score:.1f}, {len(issues)} issues)",
                status="completed",
                issues=len(issues),
                quality_score=quality_score,
            )

            return AgentResult(
                agent_name=self.name,
                status=status,
                output=output,
                followup_requests=followup_requests,
                trace_step=trace_step,
            )

        except Exception as e:
            logger.error("Sett review failed: %s", e)
            return AgentResult(
                agent_name=self.name,
                status="failed",
                output={"error": str(e)},
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="reviewing",
                    label="Code quality review failed",
                    status="failed",
                    error=str(e),
                ),
            )

    async def _dispatch_tool(
        self,
        tool_name: str,
        snippets: list[dict],
        graph_context: dict | str,
    ) -> AgentResult:
        """Dispatch to the named tool method on SettTools.

        Args:
            tool_name: Key from CAPABILITY_MAP.
            snippets: Code snippets to review.
            graph_context: Graph structure context.

        Returns:
            AgentResult wrapping the tool output.
        """
        method_name = self.CAPABILITY_MAP[tool_name]
        method = getattr(self._tools, method_name)

        if tool_name == "review_code":
            parsed = await method(snippets=snippets, graph_context=graph_context)
        elif tool_name == "score_quality":
            parsed = await method(snippets=snippets)
        else:
            logger.warning("Unknown tool '%s' reached dispatch fallthrough", tool_name)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=SettOutput(),
                followup_requests=[],
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="reviewing",
                    label=f"Dispatched {tool_name}...",
                    status="completed",
                    tool=tool_name,
                ),
            )

        if "error" in parsed:
            return AgentResult(
                agent_name=self.name,
                status="failed",
                output={"error": parsed["error"]},
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="reviewing",
                    label=f"{tool_name} failed",
                    status="failed",
                    tool=tool_name,
                    error=parsed["error"],
                ),
            )

        trace_step = build_trace_step(
            agent_name=self.name,
            action="reviewing",
            label=f"Dispatched {tool_name}... (score: {parsed.get('quality_score', 0.0):.1f})",
            status="completed",
            tool=tool_name,
        )

        return AgentResult(
            agent_name=self.name,
            status="success",
            output=SettOutput(
                review=parsed.get("review", ""),
                quality_score=parsed.get("quality_score", 0.0),
                issues=parsed.get("issues", []),
                patterns=parsed.get("patterns", []),
                recommendations=parsed.get("recommendations", []),
                missing_agents=parsed.get("missing_agents", []),
                replan_hint=str(parsed["replan_hint"])
                if parsed.get("replan_hint")
                else None,
            ),
            followup_requests=[],
            trace_step=trace_step,
        )
