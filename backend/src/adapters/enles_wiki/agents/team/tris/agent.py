import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.schemas import TrisOutput
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step
from src.adapters.enles_wiki.agents.team.tris.tools import TrisTools

logger = logging.getLogger(__name__)


class TrisDocEnricher(SubAgent):
    """Project knowledge specialist that searches and summarizes wiki documentation.

    Supports capability-based dispatch via task.context["tool"] or falls back
    to full search + summarize pipeline.
    """

    name = "Tris"
    role = "Project Knowledge Specialist"
    description = "Searches and summarizes project wiki documentation to provide enriched project context"

    CAPABILITY_MAP = {
        "search_wiki": "search_wiki",
        "summarize_docs": "summarize_docs",
    }

    def __init__(self, vector_storage, embedding_provider, generator):
        self._tools = TrisTools(
            vector_storage=vector_storage,
            embedding_provider=embedding_provider,
            generator=generator,
        )

    async def execute(self, task: AgentTask) -> AgentResult:
        """Execute a wiki enrichment task using capability dispatch or full pipeline.

        Args:
            task: The agent task containing query, context, and project_id.

        Returns:
            AgentResult with wiki_summary and sections_used.
        """
        query = task.query
        project_id = task.project_id
        tool_name = task.context.get("tool")

        if tool_name and tool_name in self.CAPABILITY_MAP:
            result = await self._dispatch_tool(tool_name, task)
            result.trace_step = build_trace_step(
                agent_name=self.name,
                action="enriching",
                label=f"Dispatched {tool_name}...",
                status="completed",
                tool=tool_name,
            )
            return result

        results, _ = await self._tools.search_wiki(query, project_id)
        if not results:
            return self._empty_result()

        chunks_text, sections_used = self._build_chunks(results)
        if not chunks_text.strip():
            return self._empty_result()

        summary = await self._tools.summarize_docs(query, chunks_text)

        trace_step = build_trace_step(
            agent_name=self.name,
            action="enriching",
            label=f"Summarizing project docs... ({len(results)} chunks)",
            status="completed",
            chunks=len(results),
            sections=sections_used[:5],
        )

        return AgentResult(
            agent_name=self.name,
            status="success",
            output=TrisOutput(
                wiki_summary=summary,
                doc_chunks=[{"section": s} for s in sections_used],
            ),
            followup_requests=[],
            trace_step=trace_step,
        )

    async def _dispatch_tool(self, tool_name: str, task: AgentTask) -> AgentResult:
        """Dispatch to the named tool method on TrisTools.

        Args:
            tool_name: Key from CAPABILITY_MAP.
            task: The original agent task.

        Returns:
            AgentResult wrapping the tool output.
        """
        method_name = self.CAPABILITY_MAP[tool_name]
        method = getattr(self._tools, method_name)

        if tool_name == "search_wiki":
            results, _ = await method(query=task.query, project_id=task.project_id)
            chunks_text, sections_used = self._build_chunks(results)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=TrisOutput(
                    wiki_summary=chunks_text,
                    doc_chunks=[{"section": s} for s in sections_used],
                ),
                followup_requests=[],
            )

        if tool_name == "summarize_docs":
            chunks_text = task.context.get("chunks_text", "")
            summary = await method(query=task.query, chunks_text=chunks_text)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=TrisOutput(wiki_summary=summary),
                followup_requests=[],
            )

        logger.warning("Unknown tool '%s' reached dispatch fallthrough", tool_name)
        return self._empty_result()

    def _build_chunks(self, results: list[dict]) -> tuple[str, list[str]]:
        """Build concatenated chunks text and section list from search results.

        Args:
            results: List of search result dicts with metadata.

        Returns:
            Tuple of (concatenated chunks text, list of section#heading strings).
        """
        chunks_text = ""
        sections_used: list[str] = []
        for hit in results:
            metadata = hit.get("metadata", {})
            text = metadata.get("text", "")
            section = metadata.get("section_slug", "")
            heading = metadata.get("heading", "")
            if text:
                chunks_text += f"\n--- {section}#{heading} ---\n{text}\n"
                sections_used.append(f"{section}#{heading}")
        return chunks_text, sections_used

    def _empty_result(self) -> AgentResult:
        """Return an empty success result with no wiki data.

        Returns:
            AgentResult with empty wiki_summary and sections_used.
        """
        return AgentResult(
            agent_name=self.name,
            status="success",
            output=TrisOutput(),
            followup_requests=[],
            trace_step=build_trace_step(
                agent_name=self.name,
                action="enriching",
                label="No wiki docs found",
                status="completed",
            ),
        )
