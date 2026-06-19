import logging
from dataclasses import dataclass, field

from libs.result import Error, Result, Return
from src.app.enles_wiki.graph import Graph
from src.app.use_cases.wiki.type_mapping import normalize_type

logger = logging.getLogger(__name__)

SEARCH_CYPHER = """
MATCH (n {project_id: $project_id})
WHERE n.chunk_type IN ['class', 'function', 'method']
AND n.name CONTAINS $query
{type_filter}
RETURN n.id AS id, n.name AS name, n.type AS ts_type, n.chunk_type AS chunk_type,
       n.file_path AS file_path, n.start_line AS start_line
ORDER BY n.name LIMIT 50
"""


@dataclass
class SearchEntitiesCommand:
    repo_id: str
    query: str
    entity_type: str | None = None


@dataclass
class SearchResult:
    results: list[dict]


class SearchEntitiesUseCase:
    """
    Search code entities by name within a repository.

    Optionally filters by entity type (class, function, method).
    """

    def __init__(self, graph: Graph):
        self.graph = graph

    async def execute(
        self, command: SearchEntitiesCommand
    ) -> Result[SearchResult, Error]:
        type_filter = ""
        params: dict = {
            "project_id": command.repo_id,
            "query": command.query,
        }
        if command.entity_type:
            type_filter = "AND n.chunk_type = $entity_type"
            params["entity_type"] = command.entity_type

        cypher = SEARCH_CYPHER.replace("{type_filter}", type_filter)
        records = await self.graph.query(cypher, params)

        results = [
            {
                "id": r.get("id", ""),
                "name": r.get("name", ""),
                "type": normalize_type(r.get("ts_type", ""), r.get("chunk_type", "")),
                "file_path": r.get("file_path", ""),
                "start_line": r.get("start_line", 0),
            }
            for r in records
        ]

        return Return.ok(SearchResult(results=results))
