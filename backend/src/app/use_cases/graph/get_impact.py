import logging
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.services.graph_traversal_service import GraphTraversalService
from src.api.schemas.graph import ImpactNode, GraphEdge, ImpactResponse

logger = logging.getLogger(__name__)


@dataclass
class GetImpactCommand:
    project_id: str
    node_id: str
    depth: int = 3


class GetImpactUseCase:
    def __init__(self, traversal: GraphTraversalService):
        self.traversal = traversal

    async def execute(self, command: GetImpactCommand) -> Result[ImpactResponse, Error]:
        try:
            raw_impact = await self.traversal.find_impact(
                project_id=command.project_id,
                node_name=command.node_id,
                depth=command.depth,
            )
            nodes = [
                ImpactNode(
                    id=n.get("id", ""),
                    label=n.get("name", ""),
                    type=n.get("type", ""),
                    file_path=n.get("file_path", ""),
                    start_line=n.get("start_line", 0),
                    distance=n.get("distance", 0),
                )
                for n in raw_impact
            ]
            return Return.ok(ImpactResponse(nodes=nodes, edges=[]))
        except Exception as e:
            logger.error(f"Error getting impact: {e}")
            return Return.err(Error(code="impact_error", message=str(e)))
