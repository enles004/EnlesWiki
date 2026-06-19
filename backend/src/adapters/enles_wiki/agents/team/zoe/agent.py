import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.schemas import ZoeOutput
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step, emit_progress
from src.adapters.enles_wiki.agents.team.zoe.tools import ZoeTools

logger = logging.getLogger(__name__)


class ZoeExternalSearcher(SubAgent):
    """External knowledge retrieval agent via MCP servers and search APIs."""

    name = "Zoe"
    role = "External Knowledge Searcher"
    description = (
        "Searches the internet and crawls documentation for external knowledge"
    )

    CAPABILITY_MAP = {
        "web_search": "web_search",
        "crawl_url": "crawl_url",
        "crawl_docs": "crawl_docs",
        "fact_check": "fact_check",
        "check_registry_versions": "check_registry_versions",
    }

    def __init__(self, tools: ZoeTools):
        self._tools = tools

    async def execute(self, task: AgentTask) -> AgentResult:
        """Execute a search/crawl task.

        Args:
            task: AgentTask with query and context

        Returns:
            AgentResult with ZoeOutput
        """
        tool_name = task.context.get("tool")
        if tool_name and tool_name in self.CAPABILITY_MAP:
            return await self._dispatch_tool(tool_name, task)

        return await self._full_pipeline(task)

    async def _full_pipeline(self, task: AgentTask) -> AgentResult:
        """Full search pipeline: web_search -> optional crawl -> format context."""
        query = task.query
        mode = task.mode.value if hasattr(task.mode, "value") else str(task.mode)

        try:
            await emit_progress(task, "Searching the web...")
            search_results = await self._tools.web_search(query)

            crawled_content = []
            if mode == "thinking" and search_results:
                await emit_progress(task, "Crawling relevant pages...")
                crawled_content = await self._tools.crawl_docs(query, max_pages=3)

            external_context = self._tools.format_external_context(
                search_results, crawled_content
            )

            return AgentResult(
                agent_name=self.name,
                status="success",
                output=ZoeOutput(
                    search_results=search_results,
                    crawled_content=crawled_content,
                    external_context=external_context,
                ),
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="searching",
                    label=f"Found {len(search_results)} results, crawled {len(crawled_content)} pages",
                    status="completed",
                ),
            )
        except Exception as e:
            logger.error("Zoe search failed: %s", e)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=ZoeOutput(),
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="searching",
                    label="Search failed",
                    status="failed",
                    error=str(e),
                ),
            )

    @staticmethod
    def _format_versions(ecosystem: str, versions: dict) -> str:
        """Format registry version results as a readable context block."""
        lines = [f"### Latest versions from {ecosystem} registry\n"]
        for pkg, ver in sorted(versions.items()):
            lines.append(f"- **{pkg}**: {ver or 'not found'}")
        return "\n".join(lines)

    async def _dispatch_tool(self, tool_name: str, task: AgentTask) -> AgentResult:
        """Dispatch to a specific tool."""
        query = task.query

        try:
            if tool_name == "web_search":
                results = await self._tools.web_search(query)
                ctx = self._tools.format_external_context(results, [])
                return AgentResult(
                    agent_name=self.name,
                    status="success",
                    output=ZoeOutput(search_results=results, external_context=ctx),
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="searching",
                        label=f"Found {len(results)} results",
                        status="completed",
                        tool=tool_name,
                    ),
                )

            if tool_name == "crawl_url":
                url = task.context.get("url", query)
                result = await self._tools.crawl_url(url)
                crawled = [result] if result else []
                ctx = self._tools.format_external_context([], crawled)
                return AgentResult(
                    agent_name=self.name,
                    status="success",
                    output=ZoeOutput(crawled_content=crawled, external_context=ctx),
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="crawling",
                        label=f"Crawled {url}",
                        status="completed",
                        tool=tool_name,
                    ),
                )

            if tool_name == "crawl_docs":
                max_pages = task.context.get("max_pages", 3)
                results = await self._tools.crawl_docs(query, max_pages)
                ctx = self._tools.format_external_context([], results)
                return AgentResult(
                    agent_name=self.name,
                    status="success",
                    output=ZoeOutput(crawled_content=results, external_context=ctx),
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="crawling",
                        label=f"Crawled {len(results)} pages",
                        status="completed",
                        tool=tool_name,
                    ),
                )

            if tool_name == "fact_check":
                claim = task.context.get("claim", query)
                result = await self._tools.fact_check(claim)
                return AgentResult(
                    agent_name=self.name,
                    status="success",
                    output=ZoeOutput(fact_check=result),
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="fact_checking",
                        label=f"Verdict: {result.get('verdict', 'unknown')}",
                        status="completed",
                        tool=tool_name,
                    ),
                )

            if tool_name == "check_registry_versions":
                result = await self._tools.check_registry_versions(task.project_id, task.query)
                versions = result.get("versions", {})
                ecosystem = result.get("ecosystem", "unknown")
                found = sum(1 for v in versions.values() if v)
                # Format as a snippet so the answer LLM can read it like any context
                formatted = self._format_versions(ecosystem, versions)
                ctx = formatted if not result.get("error") else result["error"]
                return AgentResult(
                    agent_name=self.name,
                    status="success",
                    output=ZoeOutput(external_context=ctx),
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="registry_check",
                        label=f"Registry ({ecosystem}): {found}/{len(versions)} packages resolved",
                        status="completed",
                        tool=tool_name,
                    ),
                )

        except Exception as e:
            logger.error("Zoe tool '%s' failed: %s", tool_name, e)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=ZoeOutput(),
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="searching",
                    label=f"Tool '{tool_name}' failed",
                    status="failed",
                    error=str(e),
                    tool=tool_name,
                ),
            )

        return AgentResult(
            agent_name=self.name,
            status="success",
            output=ZoeOutput(),
            trace_step=build_trace_step(
                agent_name=self.name,
                action="searching",
                label=f"Unknown tool: {tool_name}",
                status="skipped",
                tool=tool_name,
            ),
        )
