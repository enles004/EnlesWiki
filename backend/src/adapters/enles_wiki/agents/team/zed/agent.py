import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.schemas import ZedOutput
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step, emit_progress
from src.adapters.enles_wiki.agents.team.zed.tools import ZedTools
from src.domain.retrieval_plan import QueryMode

logger = logging.getLogger(__name__)


class ZedRetriever(SubAgent):
    """Code retrieval specialist that searches using hybrid and iterative retrieval.

    Supports capability-based dispatch via task.context["tool"] or falls back
    to mode-based selection (THINKING → iterative, FAST → hybrid).
    """

    name = "Zed"
    role = "Retrieval Specialist"
    description = "Fast retrieval specialist that searches code using hybrid and iterative retrieval"

    CAPABILITY_MAP = {
        "hybrid_search": "hybrid_search",
        "iterative_search": "iterative_search",
        "symbol_lookup": "symbol_lookup",
        "read_project_file": "read_project_file",
    }

    def __init__(self, retriever, iterative_retriever=None, get_repo_uc=None):
        self._tools = ZedTools(
            retriever=retriever,
            iterative_retriever=iterative_retriever,
            get_repo_uc=get_repo_uc,
        )

    async def execute(self, task: AgentTask) -> AgentResult:
        """Execute a retrieval task using capability dispatch or mode-based fallback.

        Args:
            task: The agent task containing query, context, mode, and project_id.

        Returns:
            AgentResult with retrieved snippets, trace step, and optional
            followup requests when retrieval quality is low.
        """
        queries = task.context.get("queries", []) or [task.query]
        top_k = task.context.get("top_k", 5)
        tool_name = task.context.get("tool")

        await emit_progress(task, f"Searching for {task.query[:50]}...", queries=1)

        snippets: list[dict] = []

        if tool_name and tool_name in self.CAPABILITY_MAP:
            snippets = await self._dispatch_tool(tool_name, task, queries, top_k)
        elif task.mode == QueryMode.THINKING and self._tools.has_iterative_support:
            snippets = await self._tools.iterative_search(
                queries, top_k, task.project_id
            )
        else:
            snippets = await self._tools.hybrid_search(queries, top_k, task.project_id)

        snippets = self._tools.deduplicate(snippets)
        snippets.sort(key=lambda s: s.get("score", 0.0), reverse=True)

        await emit_progress(
            task, f"Found {len(snippets)} code results", count=len(snippets)
        )

        trace_step = build_trace_step(
            agent_name=self.name,
            action="retrieving",
            label=f"Searching codebase... ({len(queries)} queries, {len(snippets)} results)",
            status="completed",
            queries=len(queries),
            results=len(snippets),
        )

        followup_requests: list[dict] = []
        if snippets:
            avg_score = sum(s.get("score", 0.0) for s in snippets) / len(snippets)
            if avg_score < 0.3 and task.mode == QueryMode.THINKING:
                trace_step["status"] = "need_more"
                followup_requests.append(
                    {
                        "agent": "Zed",
                        "reason": "Low average retrieval score, requesting deeper search",
                        "context": {"weak_queries": queries},
                    }
                )

        return AgentResult(
            agent_name=self.name,
            status=trace_step["status"],
            output=ZedOutput(snippets=snippets),
            followup_requests=followup_requests,
            trace_step=trace_step,
        )

    async def _dispatch_tool(
        self,
        tool_name: str,
        task: AgentTask,
        queries: list[str],
        top_k: int,
    ) -> list[dict]:
        """Dispatch to the named tool method on ZedTools.

        Args:
            tool_name: Key from CAPABILITY_MAP.
            task: The original agent task.
            queries: Queries to search.
            top_k: Max results per query.

        Returns:
            List of snippet dicts from the dispatched tool.
        """
        method_name = self.CAPABILITY_MAP[tool_name]
        method = getattr(self._tools, method_name)

        if tool_name == "symbol_lookup":
            return await method(
                symbol_name=task.query,
                project_id=task.project_id,
                top_k=top_k,
            )
        if tool_name == "read_project_file":
            file_path = task.context.get("file_path", "pyproject.toml")
            return await method(
                file_path=file_path,
                project_id=task.project_id,
            )

        return await method(queries, top_k, task.project_id)
