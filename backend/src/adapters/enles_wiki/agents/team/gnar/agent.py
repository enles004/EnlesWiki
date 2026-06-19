import asyncio
import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.schemas import GnarOutput
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step, emit_progress
from src.adapters.enles_wiki.agents.team.gnar.tools import GnarTools

logger = logging.getLogger(__name__)


class GnarGraphAnalyst(SubAgent):
    """Graph structure analyst that maps code dependencies, relationships,
    and call chains via graph traversal.

    Supports capability-based dispatch via task.context["tool"] or falls back
    to full analysis traversing all entities.
    """

    name = "Gnar"
    role = "Graph Structure Analyst"
    description = (
        "Maps code dependencies, relationships, and call chains via graph traversal"
    )

    CAPABILITY_MAP = {
        "find_call_chain": "find_call_chain",
        "map_dependencies": "map_dependencies",
        "impact_analysis": "impact_analysis",
        "find_circular_deps": "find_circular_deps",
        "module_analysis": "module_analysis",
    }

    def __init__(self, graph_traversal, code_search, generator):
        self._tools = GnarTools(
            graph_traversal=graph_traversal, code_search=code_search
        )
        self._generator = generator

    async def execute(self, task: AgentTask) -> AgentResult:
        """Execute a graph analysis task using capability dispatch or full analysis.

        Args:
            task: The agent task containing query, context, and project_id.

        Returns:
            AgentResult with nodes, edges, call_chains, modules, and snippets.
        """
        entities = task.context.get("entities", []) or [task.query]
        project_id = task.project_id
        file_pattern = task.context.get("file_pattern")
        tool_name = task.context.get("tool")

        if tool_name and tool_name in self.CAPABILITY_MAP:
            result = await self._dispatch_tool(tool_name, task)
            result.trace_step = build_trace_step(
                agent_name=self.name,
                action="analyzing",
                label=f"Dispatched {tool_name}... ({len(result.output.graph_context.get('nodes', []))} nodes, {len(result.output.graph_context.get('edges', []))} edges)",
                status="completed",
                tool=tool_name,
            )
            return result

        nodes: list[dict] = []
        edges: list[dict] = []
        call_chains: list[str] = []
        modules: list[dict] = []

        traversal_results = await asyncio.gather(
            *[self._tools.find_call_chain(entity, project_id) for entity in entities],
            return_exceptions=True,
        )

        for entity, result in zip(entities, traversal_results):
            if isinstance(result, Exception):
                logger.error("Graph traversal failed for '%s': %s", entity, result)
                continue
            entity_nodes, entity_edges, entity_chains = result
            nodes.extend(entity_nodes)
            edges.extend(entity_edges)
            call_chains.extend(entity_chains)

        search_nodes = await self._tools.search_code(entities, project_id, top_k=5)
        nodes.extend(search_nodes)

        modules = await self._tools.module_analysis(project_id)

        pattern_results: list[dict] = []
        if file_pattern:
            pattern_results = await self._tools.search_by_file_pattern(
                project_id, file_pattern
            )
            for pn in pattern_results:
                nodes.append(
                    {
                        "node_id": pn["node_id"],
                        "name": pn["name"],
                        "file_path": pn["file_path"],
                        "start_line": pn.get("start_line"),
                        "end_line": pn.get("end_line"),
                        "type": pn.get("type", "search_result"),
                        "score": pn.get("score", 0.5),
                    }
                )

        pattern_snippets = []
        if file_pattern:
            pattern_snippets = [
                {
                    "node_id": n.get("node_id"),
                    "name": n.get("name"),
                    "file_path": n.get("file_path"),
                    "code_text": n.get("content", n.get("code_text", "")),
                    "start_line": n.get("start_line", 0),
                    "end_line": n.get("end_line", 0),
                    "score": n.get("score", 0.5),
                }
                for n in pattern_results
            ]

        nodes = GnarTools.deduplicate_nodes(nodes)

        await emit_progress(
            task,
            f"Traversing graph relationships...",
            nodes=len(nodes),
            edges=len(edges),
        )

        trace_step = build_trace_step(
            agent_name=self.name,
            action="analyzing",
            label=f"Mapping code relationships... ({len(nodes)} nodes, {len(edges)} edges)",
            status="completed",
            nodes=len(nodes),
            edges=len(edges),
        )

        return AgentResult(
            agent_name=self.name,
            status="success",
            output=GnarOutput(
                graph_context={"nodes": nodes, "edges": edges},
                call_chains=call_chains,
                modules=modules,
                snippets=pattern_snippets,
            ),
            followup_requests=[],
            trace_step=trace_step,
        )

    async def _dispatch_tool(self, tool_name: str, task: AgentTask) -> AgentResult:
        """Dispatch to the named tool method on GnarTools.

        Args:
            tool_name: Key from CAPABILITY_MAP.
            task: The original agent task.

        Returns:
            AgentResult wrapping the tool output.
        """
        method_name = self.CAPABILITY_MAP[tool_name]
        method = getattr(self._tools, method_name)
        project_id = task.project_id

        if tool_name == "find_call_chain":
            entity_nodes, entity_edges, entity_chains = await method(
                symbol_name=task.query,
                project_id=project_id,
                direction=task.context.get("direction", "both"),
                depth=task.context.get("depth", 3),
            )
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=GnarOutput(
                    graph_context={"nodes": entity_nodes, "edges": entity_edges},
                    call_chains=entity_chains,
                ),
                followup_requests=[],
            )

        if tool_name == "map_dependencies":
            modules = await method(
                module_path=task.context.get("module_path", ""),
                project_id=project_id,
            )
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=GnarOutput(modules=modules),
                followup_requests=[],
            )

        if tool_name == "impact_analysis":
            entity_nodes, entity_edges, entity_chains = await method(
                symbol_name=task.query,
                project_id=project_id,
                change_type=task.context.get("change_type", "modify"),
            )
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=GnarOutput(
                    graph_context={"nodes": entity_nodes, "edges": entity_edges},
                    call_chains=entity_chains,
                ),
                followup_requests=[],
            )

        if tool_name == "module_analysis":
            modules = await method(project_id=project_id)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=GnarOutput(modules=modules),
                followup_requests=[],
            )

        if tool_name == "find_circular_deps":
            modules = await self._tools.module_analysis(project_id=project_id)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=GnarOutput(modules=modules),
                followup_requests=[],
            )

        logger.warning("Unknown tool '%s' reached dispatch fallthrough", tool_name)
        return AgentResult(
            agent_name=self.name,
            status="success",
            output=GnarOutput(),
            followup_requests=[],
        )
