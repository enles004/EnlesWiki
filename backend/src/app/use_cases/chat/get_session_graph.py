from dataclasses import dataclass

from libs.result import Result, Return, Error


@dataclass
class GetSessionGraphCommand:
    """Command to retrieve the code graph for a chat session."""

    session_id: str


@dataclass
class GetSessionGraphResult:
    """Result containing validated graph nodes and edges."""

    nodes: list[dict]
    edges: list[dict]


class GetSessionGraphUseCase:
    """Retrieves and validates the persisted code graph for a chat session."""

    def __init__(self, session_graph_repository):
        self.session_graph_repository = session_graph_repository

    async def execute(self, command: GetSessionGraphCommand) -> Result[GetSessionGraphResult, Error]:
        """
        Fetch and validate graph data for the given session.

        Args:
            command: GetSessionGraphCommand with session_id.

        Returns:
            Result containing GetSessionGraphResult with validated nodes and edges.
        """
        data = await self.session_graph_repository.get_graph(session_id=command.session_id)

        valid_nodes = [
            n for n in data.get("nodes", [])
            if isinstance(n, dict) and "id" in n and "label" in n and "type" in n
        ]
        valid_edges = [
            e for e in data.get("edges", [])
            if isinstance(e, dict) and "source" in e and "target" in e and "type" in e
        ]
        return Return.ok(GetSessionGraphResult(nodes=valid_nodes, edges=valid_edges))
