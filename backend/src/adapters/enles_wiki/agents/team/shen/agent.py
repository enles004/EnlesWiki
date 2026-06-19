import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.schemas import ShenOutput
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.domain.retrieval_plan import QueryMode
from src.adapters.enles_wiki.agents.team.utils import build_trace_step, emit_progress
from src.adapters.enles_wiki.agents.team.shen.tools import ShenTools

logger = logging.getLogger(__name__)


class ShenFactChecker(SubAgent):
    """Fact-checking specialist that verifies claims in answers against code references.

    Supports capability-based dispatch via task.context["tool"] or falls back
    to mode-based verification (FAST → string match, THINKING → LLM).
    """

    name = "Shen"
    role = "Fact-Checking Specialist"
    description = "Verifies factual claims in answers against code references"

    CAPABILITY_MAP = {
        "verify_claim": "verify_claim",
        "match_references": "match_references",
    }

    def __init__(self, generator):
        self._tools = ShenTools(generator=generator)

    async def execute(self, task: AgentTask) -> AgentResult:
        """Execute a fact-checking task using capability dispatch or mode-based pipeline.

        Args:
            task: The agent task containing query, context with draft_answer
                and snippets, and mode.

        Returns:
            AgentResult with claims, verified_count, flagged_count, and summary.
        """
        draft_answer = task.context.get("draft_answer", "")
        snippets = task.context.get("snippets", [])
        tool_name = task.context.get("tool")

        if tool_name and tool_name in self.CAPABILITY_MAP:
            return await self._dispatch_tool(tool_name, task, draft_answer, snippets)

        if task.mode == QueryMode.FAST:
            await emit_progress(task, "Verifying claims against source code...")
            return await self._fast_verify(task, draft_answer, snippets)

        await emit_progress(task, "Verifying claims against source code...")
        return await self._thinking_verify(task, draft_answer, snippets)

    async def _dispatch_tool(
        self,
        tool_name: str,
        task: AgentTask,
        draft_answer: str,
        snippets: list[dict],
    ) -> AgentResult:
        """Dispatch to the named tool method on ShenTools.

        Args:
            tool_name: Key from CAPABILITY_MAP.
            task: The original agent task.
            draft_answer: The draft answer text.
            snippets: Code snippets for verification.

        Returns:
            AgentResult wrapping the tool output.
        """
        method_name = self.CAPABILITY_MAP[tool_name]
        method = getattr(self._tools, method_name)

        parsed = await method(draft_answer=draft_answer, snippets=snippets)

        if "error" in parsed:
            return AgentResult(
                agent_name=self.name,
                status="failed",
                output={"error": parsed["error"]},
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="verifying",
                    label=f"{tool_name} failed",
                    status="failed",
                    tool=tool_name,
                    error=parsed["error"],
                ),
            )

        verified_count = parsed.get("verified_count", 0)
        flagged_count = parsed.get("flagged_count", 0)

        trace_step = build_trace_step(
            agent_name=self.name,
            action="verifying",
            label=f"Dispatched {tool_name}... ({verified_count} verified, {flagged_count} flagged)",
            status="completed",
            tool=tool_name,
        )

        return AgentResult(
            agent_name=self.name,
            status="success",
            output=self._parsed_to_output(parsed),
            followup_requests=[],
            trace_step=trace_step,
        )

    async def _fast_verify(
        self, task: AgentTask, draft_answer: str, snippets: list[dict]
    ) -> AgentResult:
        """Run fast string-match verification of file references.

        Args:
            task: The original agent task.
            draft_answer: The draft answer text.
            snippets: Code snippets for verification.

        Returns:
            AgentResult with verification output.
        """
        parsed = await self._tools.match_references(
            draft_answer=draft_answer, snippets=snippets
        )

        verified_count = parsed["verified_count"]
        flagged_count = parsed["flagged_count"]

        trace_step = build_trace_step(
            agent_name=self.name,
            action="verifying",
            label=f"Fact-checking... ({verified_count} verified, {flagged_count} flagged)",
            status="completed",
            claims=len(parsed["claims"]),
            verified=verified_count,
            flagged=flagged_count,
        )

        return AgentResult(
            agent_name=self.name,
            status="success",
            output=self._parsed_to_output(parsed),
            trace_step=trace_step,
        )

    async def _thinking_verify(
        self, task: AgentTask, draft_answer: str, snippets: list[dict]
    ) -> AgentResult:
        """Run LLM-based verification with followup detection.

        Args:
            task: The original agent task.
            draft_answer: The draft answer text.
            snippets: Code snippets for verification.

        Returns:
            AgentResult with verification output and optional followup requests.
        """
        parsed = await self._tools.verify_claim(
            draft_answer=draft_answer, snippets=snippets
        )

        if "error" in parsed:
            return AgentResult(
                agent_name=self.name,
                status="failed",
                output={"error": parsed["error"]},
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="verifying",
                    label="Fact-checking failed",
                    status="failed",
                    error=parsed["error"],
                ),
            )

        verified_count = parsed["verified_count"]
        flagged_count = parsed["flagged_count"]
        raw_claims = parsed.get("claims", [])

        followup_requests: list[dict] = []
        if flagged_count > 0:
            unsupported = [
                c
                for c in raw_claims
                if c.get("verdict") in ("unsupported", "incorrect")
            ]
            followup_requests.append(
                {
                    "agent": "Zed",
                    "reason": f"{flagged_count} unsupported/incorrect claims need evidence",
                    "claims": [c.get("claim", "") for c in unsupported],
                }
            )

        trace_step = build_trace_step(
            agent_name=self.name,
            action="verifying",
            label=f"Fact-checking... ({verified_count} verified, {flagged_count} flagged)",
            status="completed",
            claims=len(raw_claims),
            verified=verified_count,
            flagged=flagged_count,
        )

        return AgentResult(
            agent_name=self.name,
            status="success",
            output=self._parsed_to_output(parsed),
            followup_requests=followup_requests,
            trace_step=trace_step,
        )

    @staticmethod
    def _parsed_to_output(parsed: dict) -> ShenOutput:
        verified_count = parsed.get("verified_count", 0)
        flagged_count = parsed.get("flagged_count", 0)
        raw_claims = parsed.get("claims", [])
        return ShenOutput(
            verified=flagged_count == 0,
            issues=[
                c.get("claim", "")
                for c in raw_claims
                if c.get("verdict") in ("unsupported", "incorrect")
            ],
            references=raw_claims,
            claims=raw_claims,
            verified_count=verified_count,
            flagged_count=flagged_count,
        )
