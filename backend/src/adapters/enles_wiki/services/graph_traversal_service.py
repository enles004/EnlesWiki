import logging
from typing import Any, Dict, List

from src.app.enles_wiki.graph import Graph
from src.app.services.graph_traversal_service import GraphTraversalService

logger = logging.getLogger(__name__)


class Neo4jGraphTraversalService(GraphTraversalService):
    def __init__(self, graph_storage: Graph):
        self.graph = graph_storage

    async def find_path(
        self,
        project_id: str,
        start_node_name: str,
        end_node_name: str,
        max_depth: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Finds a shortest call path between two functions/nodes within a project.
        """
        query = f"""
        MATCH (start)
        WHERE start.project_id = $project_id AND start.name CONTAINS $start_name
        WITH start
        LIMIT 1
        MATCH (end)
        WHERE end.project_id = $project_id AND end.name CONTAINS $end_name
        WITH start, end
        LIMIT 1
        MATCH path = shortestPath((start)-[:CALLS*1..{max_depth}]->(end))
        RETURN [node in nodes(path) | {{
            id: node.id,
            name: node.name,
            type: head(labels(node)),
            file_path: node.file_path,
            start_line: node.start_line
        }}] as path_nodes
        """

        try:
            result = await self.graph.query(
                query,
                {
                    "project_id": project_id,
                    "start_name": start_node_name,
                    "end_name": end_node_name,
                },
            )
            if result:
                return result[0].get("path_nodes", [])
            return []
        except Exception as e:
            logger.error(f"Error finding path: {e}")
            return []

    async def find_impact(
        self, project_id: str, node_name: str, depth: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Finds nodes that depend on the given node (Reverse dependency).
        This answers: If I change X, what breaks? => Who calls X?
        """
        # Direction: Who calls me? (Incoming CALLS)
        query = f"""
        MATCH (target)
        WHERE target.project_id = $project_id AND target.name CONTAINS $node_name
        WITH target
        LIMIT 1
        MATCH (caller)-[:CALLS*1..{depth}]->(target)
        RETURN DISTINCT caller.id as id,
                        caller.name as name,
                        caller.file_path as file_path,
                        caller.start_line as start_line,
                        head(labels(caller)) as type,
                        length(shortestPath((caller)-[:CALLS*1..5]->(target))) as distance
        ORDER BY distance ASC
        LIMIT 20
        """

        try:
            return await self.graph.query(
                query, {"project_id": project_id, "node_name": node_name}
            )
        except Exception as e:
            logger.error(f"Error finding impact: {e}")
            return []

    async def find_circular_dependencies(self, project_id: str) -> List[Dict[str, Any]]:
        # Simple cycle detection for CALLS
        # WARNING: This can be expensive on large graphs. Limit to 5 hops.
        query = """
        MATCH (n)-[r:CALLS]->(m)
        WHERE n.project_id = $project_id AND m.project_id = $project_id
        MATCH path = (m)-[:CALLS*1..5]->(n)
        RETURN [node in nodes(path) | node.name] as cycle_names,
               [node in nodes(path) | node.file_path] as cycle_files
        LIMIT 5
        """
        try:
            return await self.graph.query(query, {"project_id": project_id})
        except Exception as e:
            logger.error(f"Error finding circular dependencies: {e}")
            return []

    async def analyze_module_dependencies(self, project_id: str) -> Dict[str, Any]:
        """
        Analyzes dependencies between top-level modules (directories) based on function calls.
        Returns a matrix or list of cross-module calls.
        """
        query = """
        MATCH (caller)-[:CALLS]->(callee)
        WHERE caller.project_id = $project_id AND callee.project_id = $project_id
        AND caller.file_path IS NOT NULL AND callee.file_path IS NOT NULL
        WITH caller, callee,
             split(caller.file_path, '/')[0] as caller_module,
             split(callee.file_path, '/')[0] as callee_module
        WHERE caller_module <> callee_module
        RETURN caller_module, callee_module, count(*) as call_count
        ORDER BY call_count DESC
        LIMIT 50
        """
        try:
            result = await self.graph.query(query, {"project_id": project_id})
            return result
        except Exception as e:
            logger.error(f"Error analyzing module dependencies: {e}")
            return []

    async def find_outbound_calls(
        self, project_id: str, start_node_name: str, depth: int = 2
    ) -> List[List[Dict[str, Any]]]:
        query = f"""
        MATCH (start)
        WHERE start.project_id = $project_id AND start.name CONTAINS $start_name
        WITH start
        LIMIT 1
        MATCH path = (start)-[:CALLS*1..{depth}]->(callee)
        RETURN [node in nodes(path) | {{
            id: node.id,
            name: node.name,
            type: head(labels(node)),
            file_path: node.file_path,
            start_line: node.start_line
        }}] as path_nodes
        LIMIT 20
        """
        try:
            result = await self.graph.query(
                query,
                {"project_id": project_id, "start_name": start_node_name},
            )
            return [r.get("path_nodes", []) for r in result]
        except Exception as e:
            logger.error(f"Error finding outbound calls: {e}")
            return []
