import logging
import re

from src.adapters.enles_wiki.agents.team.mermaid_sanitizer import sanitize_mermaid
from src.adapters.enles_wiki.agents.team.prompts.hwei_prompt import (
    SEQUENCE_DIAGRAM_PROMPT,
    ARCHITECTURE_DIAGRAM_PROMPT,
    CLASS_DIAGRAM_PROMPT,
    ERD_DIAGRAM_PROMPT,
    STATE_DIAGRAM_PROMPT,
    ACTIVITY_DIAGRAM_PROMPT,
    USE_CASE_DIAGRAM_PROMPT,
)

DIAGRAM_PROMPTS = {
    "sequence": SEQUENCE_DIAGRAM_PROMPT,
    "architecture": ARCHITECTURE_DIAGRAM_PROMPT,
    "class_diagram": CLASS_DIAGRAM_PROMPT,
    "erd": ERD_DIAGRAM_PROMPT,
    "state_diagram": STATE_DIAGRAM_PROMPT,
    "activity_diagram": ACTIVITY_DIAGRAM_PROMPT,
    "use_case": USE_CASE_DIAGRAM_PROMPT,
}

logger = logging.getLogger(__name__)


class HweiTools:
    """Mermaid diagram generation tools used by the Hwei agent."""

    CAPABILITY_MAP = {
        "generate_diagram": "generate_diagram",
    }

    def __init__(self, generator):
        self._generator = generator

    def format_snippets(self, snippets: list[dict]) -> str:
        if not snippets:
            return "No code snippets available."
        parts = []
        for s in snippets:
            file_path = s.get("file_path", "unknown")
            code_text = s.get("code_text", "")
            parts.append(f"- {file_path}: {code_text[:200]}")
        return "\n".join(parts)

    def format_graph_data(self, graph_context: dict) -> str:
        if not graph_context:
            return "No graph data available."
        parts = []
        nodes = graph_context.get("nodes", [])
        edges = graph_context.get("edges", [])

        if nodes:
            parts.append("Nodes: " + ", ".join(str(n) for n in nodes[:20]))
        if edges:
            edge_strs = []
            for e in edges[:20]:
                src = e.get("source", "?")
                tgt = e.get("target", "?")
                rel = e.get("relationship", "")
                edge_strs.append(f"{src} --[{rel}]--> {tgt}")
            parts.append("Edges:\n" + "\n".join(edge_strs))

        return "\n\n".join(parts) if parts else "No graph data available."

    def parse_mermaid_code(self, raw: str) -> str | None:
        """Extract clean Mermaid syntax from LLM output.

        The LLM may wrap the diagram in markdown fences or add extra text.
        This function strips those and returns the raw diagram code.

        Args:
            raw: Raw string output from the LLM.

        Returns:
            Cleaned Mermaid code string, or None if extraction failed.
        """
        stripped = raw.strip()

        # Case 1: wrapped in ```mermaid ... ``` or ``` ... ```
        fence_match = re.search(
            r"```(?:mermaid)?\s*\n?(.*?)```", stripped, re.DOTALL | re.IGNORECASE
        )
        if fence_match:
            code = fence_match.group(1).strip()
            if code:
                return sanitize_mermaid(code)

        # Case 2: raw mermaid (starts with a known diagram keyword)
        _MERMAID_STARTS = (
            "flowchart", "graph ", "sequenceDiagram", "classDiagram",
            "erDiagram", "stateDiagram", "gantt", "pie", "journey",
            "mindmap", "timeline", "gitGraph",
        )
        if any(stripped.startswith(kw) for kw in _MERMAID_STARTS):
            return sanitize_mermaid(stripped)

        return None

    async def generate_diagram(
        self, diagram_type: str, query: str, snippets: list[dict], graph_context: dict
    ) -> str | None:
        """Generate a Mermaid diagram for the given query and code context.

        Args:
            diagram_type: Type of diagram (e.g. "architecture", "sequence").
            query: The user query to illustrate.
            snippets: Code snippets from retrieval context.
            graph_context: Graph nodes and edges from the code graph.

        Returns:
            Mermaid diagram code string, or None if generation failed.
        """
        formatted_snippets = self.format_snippets(snippets)
        formatted_graph = self.format_graph_data(graph_context)

        prompt_template = DIAGRAM_PROMPTS.get(diagram_type) or DIAGRAM_PROMPTS["architecture"]
        prompt = prompt_template.format(
            query=query,
            snippets=formatted_snippets,
            graph_data=formatted_graph,
        )

        result = await self._generator.generate(
            query=prompt,
            name="plan",
            profile_name="planner",
        )

        if result.is_err():
            return None

        raw = result.ok_value
        if isinstance(raw, str):
            return self.parse_mermaid_code(raw)

        content = getattr(raw, "content", None)
        if content:
            return self.parse_mermaid_code(str(content))

        return self.parse_mermaid_code(str(raw))
