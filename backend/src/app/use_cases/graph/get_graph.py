import logging
from collections import Counter
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.enles_wiki.graph import Graph
from src.api.schemas.graph import GraphNode, GraphEdge, GraphStats, GraphResponse

logger = logging.getLogger(__name__)

GET_NODES_CYPHER = """
MATCH (n {project_id: $project_id})
RETURN n.id AS n_id, n.name AS n_name, n.chunk_type AS n_chunk_type,
       n.file_path AS n_file_path, n.start_line AS n_start_line,
       n.end_line AS n_end_line
"""

GET_EDGES_CYPHER = """
MATCH (a {project_id: $project_id})-[r:CALLS|IMPORTS|EXTENDS|IMPLEMENTS|CONTAINS|DEFINES]->(b {project_id: $project_id})
RETURN a.id AS a_id, b.id AS b_id, type(r) AS rel_type
"""


@dataclass
class GetGraphCommand:
    project_id: str


class GetGraphUseCase:
    def __init__(self, graph: Graph):
        self.graph = graph

    async def execute(self, command: GetGraphCommand) -> Result[GraphResponse, Error]:
        try:
            raw_nodes = await self.graph.query(
                GET_NODES_CYPHER, {"project_id": command.project_id}
            )
            raw_edges = await self.graph.query(
                GET_EDGES_CYPHER, {"project_id": command.project_id}
            )

            nodes = [
                GraphNode(
                    id=r["n_id"],
                    label=r["n_name"] or "<unnamed>",
                    type=r["n_chunk_type"] or "unknown",
                    file_path=r["n_file_path"] or "<unknown>",
                    start_line=r["n_start_line"],
                    end_line=r.get("n_end_line"),
                )
                for r in raw_nodes
                if r.get("n_id")
            ]

            edges = [
                GraphEdge(
                    source=r["a_id"],
                    target=r["b_id"],
                    type=r["rel_type"],
                )
                for r in raw_edges
                if r.get("a_id") and r.get("b_id")
            ]

            type_counts = Counter(n.type for n in nodes)
            file_counts = Counter(n.file_path for n in nodes)

            stats = GraphStats(
                total_nodes=len(nodes),
                total_edges=len(edges),
                by_type=dict(type_counts),
                by_file=dict(file_counts),
            )

            return Return.ok(GraphResponse(nodes=nodes, edges=edges, stats=stats))
        except Exception as e:
            logger.error(f"Error getting graph: {e}")
            return Return.err(Error(code="graph_query_error", message=str(e)))
