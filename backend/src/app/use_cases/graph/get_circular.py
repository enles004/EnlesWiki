import logging
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.services.graph_traversal_service import GraphTraversalService
from src.api.schemas.graph import CircularDependency, CircularResponse

logger = logging.getLogger(__name__)


@dataclass
class GetCircularCommand:
    project_id: str


class GetCircularUseCase:
    def __init__(self, traversal: GraphTraversalService):
        self.traversal = traversal

    async def execute(
        self, command: GetCircularCommand
    ) -> Result[CircularResponse, Error]:
        try:
            raw_cycles = await self.traversal.find_circular_dependencies(
                project_id=command.project_id
            )
            cycles = [
                CircularDependency(
                    cycle=c.get("cycle_names", []),
                    files=c.get("cycle_files", []),
                )
                for c in raw_cycles
            ]
            return Return.ok(CircularResponse(cycles=cycles))
        except Exception as e:
            logger.error(f"Error finding circular deps: {e}")
            return Return.err(Error(code="circular_error", message=str(e)))
