import logging

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult
from src.app.enles_wiki.agents.team.schemas import HweiOutput, DiagramEntry
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.adapters.enles_wiki.agents.team.utils import build_trace_step, emit_progress
from src.adapters.enles_wiki.agents.team.hwei.tools import HweiTools

logger = logging.getLogger(__name__)

class HweiDiagramIllustrator(SubAgent):
    """Diagram illustrator that generates Mermaid diagrams from code context.

    Supports capability-based dispatch via task.context['tool'] or falls back
    to dynamic context-based layout selection.
    """

    name = "Hwei"
    role = "Diagram Illustrator"
    description = (
        "Generates Mermaid diagrams (sequence, architecture, class, ERD) from code context"
    )

    CAPABILITY_MAP = {
        "generate_diagram": "generate_diagram",
    }

    def __init__(self, generator):
        self._tools = HweiTools(generator=generator)

    async def execute(self, task: AgentTask) -> AgentResult:
        """Execute a diagram illustration task.

        Args:
            task: The agent task containing query, context with snippets,
                graph_context, and intent.

        Returns:
            AgentResult with diagrams list containing mermaid_code.
        """
        snippets = task.context.get("snippets", [])
        graph_context = task.context.get("graph_context", {})
        tool_name = task.context.get("tool")

        if tool_name and tool_name in self.CAPABILITY_MAP:
            return await self._dispatch_tool(tool_name, task)

        # Get diagram_type directly from context/inputs, fallback based on context presence
        diagram_type = task.context.get("diagram_type") or task.context.get("inputs", {}).get("diagram_type")
        if not diagram_type:
            nodes = graph_context.get("nodes", [])
            edges = graph_context.get("edges", [])
            has_graph = bool(nodes or edges)
            if len(snippets) < 2 and not has_graph:
                diagram_type = None
            elif has_graph:
                diagram_type = "architecture"
            else:
                diagram_type = "sequence"

        if diagram_type is None:
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=HweiOutput(),
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="illustrating",
                    label="Skipped diagram generation (insufficient context)",
                    status="skipped",
                ),
            )

        try:
            await emit_progress(task, "Generating diagram from code context...")
            mermaid_code = await self._tools.generate_diagram(
                diagram_type, task.query, snippets, graph_context
            )

            if not mermaid_code:
                return AgentResult(
                    agent_name=self.name,
                    status="success",
                    output=HweiOutput(),
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="illustrating",
                        label="Diagram generation produced no output",
                        status="skipped",
                    ),
                )

            trace_step = build_trace_step(
                agent_name=self.name,
                action="illustrating",
                label=f"Generated {diagram_type} diagram",
                status="completed",
                diagram_type=diagram_type,
            )

            linked_nodes = self._extract_linked_nodes(graph_context, mermaid_code)

            diagram_entry = DiagramEntry(
                type=diagram_type,
                mermaid_code=mermaid_code,
                diagram_type="mermaid",
                caption=f"{diagram_type} diagram",
                linked_nodes=linked_nodes,
            )

            return AgentResult(
                agent_name=self.name,
                status="success",
                output=HweiOutput(diagrams=[diagram_entry]),
                trace_step=trace_step,
            )

        except Exception as e:
            logger.error("Hwei diagram generation failed: %s", e)
            return AgentResult(
                agent_name=self.name,
                status="success",
                output=HweiOutput(),
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="illustrating",
                    label="Diagram generation failed",
                    status="failed",
                    error=str(e),
                ),
            )

    async def _dispatch_tool(self, tool_name: str, task: AgentTask) -> AgentResult:
        method_name = self.CAPABILITY_MAP[tool_name]
        method = getattr(self._tools, method_name)

        if tool_name == "generate_diagram":
            diagram_type = task.context.get("diagram_type", "architecture")
            snippets = task.context.get("snippets", [])
            graph_context = task.context.get("graph_context", {})

            mermaid_code = await method(
                diagram_type=diagram_type,
                query=task.query,
                snippets=snippets,
                graph_context=graph_context,
            )

            if not mermaid_code:
                return AgentResult(
                    agent_name=self.name,
                    status="success",
                    output=HweiOutput(),
                    trace_step=build_trace_step(
                        agent_name=self.name,
                        action="illustrating",
                        label=f"Dispatched {tool_name} — no output",
                        status="completed",
                        tool=tool_name,
                    ),
                )

            linked_nodes = self._extract_linked_nodes(graph_context, mermaid_code)
            diagram_entry = DiagramEntry(
                type=diagram_type,
                mermaid_code=mermaid_code,
                diagram_type="mermaid",
                caption=f"{diagram_type} diagram",
                linked_nodes=linked_nodes,
            )

            return AgentResult(
                agent_name=self.name,
                status="success",
                output=HweiOutput(diagrams=[diagram_entry]),
                trace_step=build_trace_step(
                    agent_name=self.name,
                    action="illustrating",
                    label=f"Dispatched {tool_name}...",
                    status="completed",
                    tool=tool_name,
                ),
            )

        logger.warning("Unknown tool '%s' reached dispatch fallthrough", tool_name)
        return AgentResult(
            agent_name=self.name,
            status="success",
            output=HweiOutput(),
            trace_step=build_trace_step(
                agent_name=self.name,
                action="illustrating",
                label=f"Unknown tool: {tool_name}",
                status="skipped",
                tool=tool_name,
            ),
        )

    def _extract_linked_nodes(self, graph_context: dict, mermaid_code: str) -> list[str]:
        if not graph_context:
            return []

        nodes = graph_context.get("nodes", [])
        if not nodes:
            return []

        node_ids = set()
        for n in nodes:
            if isinstance(n, dict) and "id" in n:
                node_ids.add(str(n["id"]))
            else:
                node_ids.add(str(n))

        linked = []
        code_lower = mermaid_code.lower()
        for nid in node_ids:
            if nid.lower() in code_lower:
                linked.append(nid)

        return linked
