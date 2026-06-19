import asyncio
import logging

logger = logging.getLogger(__name__)


class GnarTools:
    """Graph analysis tools used by the Gnar agent for code structure traversal."""

    def __init__(self, graph_traversal, code_search):
        self._graph_traversal = graph_traversal
        self._code_search = code_search

    async def find_call_chain(
        self,
        symbol_name: str,
        project_id: str,
        direction: str = "both",
        depth: int = 3,
    ) -> tuple[list[dict], list[dict], list[str]]:
        """Trace callers and callees for a symbol via graph traversal.

        Args:
            symbol_name: The function or class name to trace.
            project_id: Target project identifier.
            direction: "inbound", "outbound", or "both".
            depth: Maximum traversal depth.

        Returns:
            Tuple of (nodes, edges, call_chains).
        """
        nodes: list[dict] = []
        edges: list[dict] = []
        call_chains: list[str] = []

        if direction in ("inbound", "both"):
            impact = await self._graph_traversal.find_impact(project_id, symbol_name)
            for item in impact:
                nodes.append(
                    {
                        "node_id": item.get("id"),
                        "name": item.get("name"),
                        "file_path": item.get("file_path"),
                        "start_line": item.get("start_line"),
                        "type": item.get("type"),
                        "distance": item.get("distance"),
                    }
                )
                edges.append(
                    {
                        "source": item.get("name"),
                        "target": symbol_name,
                        "relation": "calls",
                        "distance": item.get("distance"),
                    }
                )

        if direction in ("outbound", "both"):
            outbound = await self._graph_traversal.find_outbound_calls(
                project_id, symbol_name
            )
            for path in outbound:
                chain_parts: list[str] = []
                for i, node in enumerate(path):
                    node_entry = {
                        "node_id": node.get("id"),
                        "name": node.get("name"),
                        "file_path": node.get("file_path"),
                        "start_line": node.get("start_line"),
                        "type": node.get("type"),
                    }
                    nodes.append(node_entry)
                    chain_parts.append(node.get("name", ""))
                    if i > 0:
                        edges.append(
                            {
                                "source": path[i - 1].get("name"),
                                "target": node.get("name"),
                                "relation": "calls",
                            }
                        )
                if chain_parts:
                    call_chains.append(" -> ".join(chain_parts))

        return nodes, edges, call_chains

    async def map_dependencies(self, module_path: str, project_id: str) -> list[dict]:
        """Map dependencies for a given module path.

        Args:
            module_path: File path or module identifier to analyze.
            project_id: Target project identifier.

        Returns:
            List of dependency dicts with source_module, target_module, call_count.
        """
        module_deps = await self._graph_traversal.analyze_module_dependencies(
            project_id
        )
        modules: list[dict] = []
        for dep in module_deps:
            modules.append(
                {
                    "source_module": dep.get("caller_module"),
                    "target_module": dep.get("callee_module"),
                    "call_count": dep.get("call_count", 0),
                }
            )
        return modules

    async def impact_analysis(
        self,
        symbol_name: str,
        project_id: str,
        change_type: str = "modify",
    ) -> tuple[list[dict], list[dict], list[str]]:
        """Analyze blast radius of a change to the given symbol.

        Args:
            symbol_name: The symbol being changed.
            project_id: Target project identifier.
            change_type: Type of change (modify, remove, rename).

        Returns:
            Tuple of (nodes, edges, call_chains) from find_call_chain.
        """
        return await self.find_call_chain(symbol_name, project_id, direction="inbound")

    async def search_code(
        self, entities: list[str], project_id: str, top_k: int = 5
    ) -> list[dict]:
        """Run parallel code searches for multiple entities.

        Args:
            entities: List of entity names to search.
            project_id: Target project identifier.
            top_k: Maximum results per entity.

        Returns:
            List of search result node dicts.
        """
        results = await asyncio.gather(
            *[
                self._code_search.search(project_id, entity, top_k=top_k)
                for entity in entities
            ],
            return_exceptions=True,
        )

        nodes: list[dict] = []
        for entity, result in zip(entities, results):
            if isinstance(result, Exception):
                logger.error("Code search failed for '%s': %s", entity, result)
                continue
            for item in result:
                nodes.append(
                    {
                        "node_id": item.get("node_id"),
                        "name": item.get("name", entity),
                        "file_path": item.get("file_path"),
                        "start_line": item.get("start_line"),
                        "end_line": item.get("end_line"),
                        "score": item.get("score", 0.0),
                        "type": "search_result",
                    }
                )
        return nodes

    async def module_analysis(self, project_id: str) -> list[dict]:
        """Analyze module-level dependencies for a project.

        Args:
            project_id: Target project identifier.

        Returns:
            List of module dependency dicts.
        """
        return await self.map_dependencies("", project_id)

    async def search_by_file_pattern(
        self, project_id: str, file_pattern: str
    ) -> list[dict]:
        """Search for code nodes matching a file path pattern via raw Cypher.

        Args:
            project_id: Target project identifier.
            file_pattern: Substring to match against file_path.

        Returns:
            List of node dicts matching the file pattern.
        """
        nodes: list[dict] = []
        try:
            cypher = """
            MATCH (n {project_id: $project_id})
            WHERE n.file_path CONTAINS $pattern
              AND n.chunk_type IS NOT NULL
            RETURN n.id AS node_id, n.name AS name, n.file_path AS file_path,
                   n.start_line AS start_line, n.end_line AS end_line,
                   n.chunk_type AS type, n.content AS content
            """
            result = await self._graph_traversal.graph.query(
                cypher, {"project_id": project_id, "pattern": file_pattern}
            )
            for row in result:
                nodes.append(
                    {
                        "node_id": row.get("node_id"),
                        "name": row.get("name"),
                        "file_path": row.get("file_path"),
                        "start_line": row.get("start_line"),
                        "end_line": row.get("end_line"),
                        "type": row.get("type"),
                        "code_text": row.get("content", ""),
                        "score": 0.5,
                    }
                )
        except Exception as e:
            logger.error("File pattern search failed: %s", e)
        return nodes

    @staticmethod
    def deduplicate_nodes(nodes: list[dict]) -> list[dict]:
        """Deduplicate nodes by node_id, preserving first occurrence.

        Args:
            nodes: List of node dicts with optional node_id keys.

        Returns:
            Deduplicated list of node dicts.
        """
        seen: set[str] = set()
        unique: list[dict] = []
        for node in nodes:
            node_id = node.get("node_id")
            if node_id is None or node_id not in seen:
                if node_id is not None:
                    seen.add(node_id)
                unique.append(node)
        return unique
