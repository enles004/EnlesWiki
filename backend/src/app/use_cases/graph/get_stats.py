import logging
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.enles_wiki.graph import Graph
from src.api.schemas.graph import GraphStats

logger = logging.getLogger(__name__)

COUNT_BY_TYPE_CYPHER = """
MATCH (n {project_id: $project_id})
RETURN n.chunk_type AS type, count(n) AS count
"""

COUNT_EDGES_CYPHER = """
MATCH ({project_id: $project_id})-[r:CALLS]->({project_id: $project_id})
RETURN count(r) AS total
"""

COUNT_BY_FILE_CYPHER = """
MATCH (n {project_id: $project_id})
RETURN n.file_path AS file_path, count(n) AS count
"""


@dataclass
class GetGraphStatsCommand:
    project_id: str


class GetGraphStatsUseCase:
    def __init__(self, graph: Graph):
        self.graph = graph

    async def execute(self, command: GetGraphStatsCommand) -> Result[GraphStats, Error]:
        try:
            type_rows = await self.graph.query(
                COUNT_BY_TYPE_CYPHER, {"project_id": command.project_id}
            )
            edge_rows = await self.graph.query(
                COUNT_EDGES_CYPHER, {"project_id": command.project_id}
            )
            file_rows = await self.graph.query(
                COUNT_BY_FILE_CYPHER, {"project_id": command.project_id}
            )

            by_type = {r["type"]: r["count"] for r in type_rows if r.get("type")}
            total_edges = edge_rows[0]["total"] if edge_rows else 0
            by_file = {
                r["file_path"]: r["count"] for r in file_rows if r.get("file_path")
            }
            total_nodes = sum(by_type.values())

            return Return.ok(
                GraphStats(
                    total_nodes=total_nodes,
                    total_edges=total_edges,
                    by_type=by_type,
                    by_file=by_file,
                )
            )
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return Return.err(Error(code="stats_query_error", message=str(e)))
