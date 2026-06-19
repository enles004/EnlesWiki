import logging
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.services.graph_traversal_service import GraphTraversalService
from src.api.schemas.graph import GraphNode, GraphEdge, PathResponse

logger = logging.getLogger(__name__)


@dataclass
class GetPathsCommand:
    project_id: str
    from_id: str
    to_id: str


class GetPathsUseCase:
    def __init__(self, traversal: GraphTraversalService):
        self.traversal = traversal

    async def execute(self, command: GetPathsCommand) -> Result[PathResponse, Error]:
        try:
            raw_path = await self.traversal.find_path(
                project_id=command.project_id,
                start_node_name=command.from_id,
                end_node_name=command.to_id,
            )
            path_nodes = [
                GraphNode(
                    id=n.get("id", ""),
                    label=n.get("name", ""),
                    type=n.get("type", ""),
                    file_path=n.get("file_path", ""),
                    start_line=n.get("start_line", 0),
                )
                for n in raw_path
            ]
            edges = [
                GraphEdge(
                    source=path_nodes[i].id, target=path_nodes[i + 1].id, type="CALLS"
                )
                for i in range(len(path_nodes) - 1)
            ]
            return Return.ok(PathResponse(path=path_nodes, edges=edges))
        except Exception as e:
            logger.error(f"Error finding path: {e}")
            return Return.err(Error(code="path_error", message=str(e)))
