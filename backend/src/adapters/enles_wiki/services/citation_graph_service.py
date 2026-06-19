import logging

logger = logging.getLogger(__name__)


class CitationGraphService:
    """
    Fetches the code relationship graph surrounding a set of citation nodes from Neo4j.
    """

    def __init__(self, neo4j_storage):
        self._neo4j = neo4j_storage

    async def fetch(self, node_ids: list[str], project_id: str) -> dict:
        """
        Retrieve nodes and edges for the given IDs plus their first-degree neighbors.

        Args:
            node_ids: List of Neo4j node IDs to build the graph around.
            project_id: Project identifier used to scope Neo4j queries.

        Returns:
            Dict with 'nodes' and 'edges' lists.
        """
        if not node_ids:
            return {"nodes": [], "edges": []}

        node_ids_str = ", ".join([f'"{nid}"' for nid in node_ids])

        cypher_nodes = f"""
        MATCH (n {{project_id: $project_id}})
        WHERE n.id IN [{node_ids_str}]
        RETURN n.id AS id, n.name AS label,
               COALESCE(n.chunk_type, 'function') AS type,
               n.file_path AS file_path,
               n.start_line AS start_line,
               n.end_line AS end_line
        """
        nodes_result = await self._neo4j.query(cypher_nodes, {"project_id": project_id})

        all_node_ids = set(node_ids)
        for row in nodes_result:
            all_node_ids.add(row["id"])

        cypher_neighbors = f"""
        MATCH (center {{project_id: $project_id}})-[r]-(neighbor {{project_id: $project_id}})
        WHERE center.id IN [{node_ids_str}]
          AND neighbor.id IS NOT NULL
        RETURN DISTINCT neighbor.id AS id, neighbor.name AS label,
               COALESCE(neighbor.chunk_type, 'function') AS type,
               neighbor.file_path AS file_path,
               neighbor.start_line AS start_line,
               neighbor.end_line AS end_line
        """
        neighbors_result = await self._neo4j.query(
            cypher_neighbors, {"project_id": project_id}
        )

        for row in neighbors_result:
            all_node_ids.add(row["id"])

        nodes = list(
            {n["id"]: n for n in nodes_result + neighbors_result}.values()
        )
        nodes_list = [
            {
                "id": n["id"],
                "label": n["label"] or "",
                "type": n["type"] or "function",
                "file_path": n.get("file_path", "") or "",
                "start_line": n.get("start_line"),
            }
            for n in nodes
        ]

        all_ids_str = ", ".join([f'"{nid}"' for nid in all_node_ids])
        cypher_edges = f"""
        MATCH (a {{project_id: $project_id}})-[r]->(b {{project_id: $project_id}})
        WHERE a.id IN [{all_ids_str}] AND b.id IN [{all_ids_str}]
        RETURN DISTINCT a.id AS source, b.id AS target, type(r) AS type
        """
        edges_result = await self._neo4j.query(
            cypher_edges, {"project_id": project_id}
        )
        edges_list = [
            {"source": e["source"], "target": e["target"], "type": e["type"]}
            for e in edges_result
        ]

        return {"nodes": nodes_list, "edges": edges_list}
