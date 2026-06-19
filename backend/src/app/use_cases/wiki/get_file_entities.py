import logging
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.enles_wiki.graph import Graph
from src.app.use_cases.wiki.type_mapping import normalize_type

logger = logging.getLogger(__name__)

FILE_ENTITIES_CYPHER = """
MATCH (n {project_id: $project_id, file_path: $file_path})
WHERE n.chunk_type IN ['class', 'function', 'method']
RETURN n.id AS id, n.name AS name, n.type AS ts_type, n.chunk_type AS chunk_type,
       n.start_line AS start_line, n.end_line AS end_line, n.description AS description
ORDER BY n.start_line
"""


@dataclass
class GetFileEntitiesCommand:
    repo_id: str
    file_path: str


@dataclass
class GetFileEntitiesResult:
    file_path: str
    entities: list[dict]


class GetFileEntitiesUseCase:
    """
    List all code entities within a single file.
    """

    def __init__(self, graph: Graph):
        self.graph = graph

    async def execute(
        self, command: GetFileEntitiesCommand
    ) -> Result[GetFileEntitiesResult, Error]:
        records = await self.graph.query(
            FILE_ENTITIES_CYPHER,
            {"project_id": command.repo_id, "file_path": command.file_path},
        )

        entities = [
            {
                "id": r.get("id", ""),
                "name": r.get("name", ""),
                "type": normalize_type(r.get("ts_type", ""), r.get("chunk_type", "")),
                "file_path": command.file_path,
                "start_line": r.get("start_line", 0),
                "end_line": r.get("end_line"),
                "description": r.get("description"),
            }
            for r in records
        ]

        return Return.ok(
            GetFileEntitiesResult(file_path=command.file_path, entities=entities)
        )
