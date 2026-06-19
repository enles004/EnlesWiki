import json
import logging
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.enles_wiki.graph import Graph
from src.app.use_cases.wiki.type_mapping import normalize_type

logger = logging.getLogger(__name__)

GET_ENTITY_CYPHER = """
MATCH (n {id: $node_id, project_id: $project_id}) RETURN n
"""

GET_CALLERS_CYPHER = """
MATCH (caller)-[:CALLS]->(n {id: $node_id, project_id: $project_id})
RETURN caller.id AS id, caller.name AS name, caller.type AS ts_type,
       caller.chunk_type AS chunk_type, caller.file_path AS file_path, caller.start_line AS start_line
"""

GET_CALLEES_CYPHER = """
MATCH (n {id: $node_id, project_id: $project_id})-[:CALLS]->(callee)
RETURN callee.id AS id, callee.name AS name, callee.type AS ts_type,
       callee.chunk_type AS chunk_type, callee.file_path AS file_path, callee.start_line AS start_line
"""

GET_PARENT_CYPHER = """
MATCH (p {name: $name, project_id: $project_id, chunk_type: 'class'})
RETURN p.id AS id, p.name AS name, p.type AS ts_type, p.chunk_type AS chunk_type,
       p.file_path AS file_path, p.start_line AS start_line LIMIT 1
"""


@dataclass
class GetEntityCommand:
    repo_id: str
    node_id: str


@dataclass
class GetEntityResult:
    entity: dict


class GetEntityUseCase:
    """
    Retrieve full details for a single code entity.

    Includes source code, docstring, parameters, callers, callees,
    and parent class (if any).
    """

    def __init__(self, graph: Graph):
        self.graph = graph

    async def execute(
        self, command: GetEntityCommand
    ) -> Result[GetEntityResult, Error]:
        params = {"node_id": command.node_id, "project_id": command.repo_id}

        records = await self.graph.query(GET_ENTITY_CYPHER, params)
        if not records:
            return Return.err(
                Error(code="entity_not_found", message="Entity not found")
            )

        node = records[0]["n"]

        callers = await self._fetch_related(GET_CALLERS_CYPHER, params)
        callees = await self._fetch_related(GET_CALLEES_CYPHER, params)
        parent = await self._fetch_parent(node, command.repo_id)

        decorators = self._parse_json_field(node.get("decorators"), [])
        semantic_metadata = self._parse_json_field(node.get("semantic_metadata"), None)

        entity = {
            "id": node.get("id", ""),
            "name": node.get("name", ""),
            "type": normalize_type(node.get("type", ""), node.get("chunk_type", "")),
            "file_path": node.get("file_path", ""),
            "start_line": node.get("start_line") or 0,
            "end_line": node.get("end_line"),
            "description": node.get("description"),
            "source_code": node.get("content", ""),
            "docstring": node.get("docstring"),
            "parameters": node.get("parameters"),
            "return_type": node.get("return_type"),
            "decorators": decorators,
            "semantic_metadata": semantic_metadata,
            "callers": callers,
            "callees": callees,
            "parent": parent,
        }

        return Return.ok(GetEntityResult(entity=entity))

    async def _fetch_related(self, cypher: str, params: dict) -> list[dict]:
        """
        Fetch caller or callee entities from a Cypher query.
        """
        records = await self.graph.query(cypher, params)
        return [
            {
                "id": r.get("id", ""),
                "name": r.get("name", ""),
                "type": normalize_type(r.get("ts_type", ""), r.get("chunk_type", "")),
                "file_path": r.get("file_path", ""),
                "start_line": r.get("start_line") or 0,
            }
            for r in records
        ]

    async def _fetch_parent(self, node: dict, project_id: str) -> dict | None:
        """
        Resolve the parent class using the node's parent_context property.
        """
        parent_name = node.get("parent_context")
        if not parent_name:
            return None

        records = await self.graph.query(
            GET_PARENT_CYPHER,
            {"name": parent_name, "project_id": project_id},
        )
        if not records:
            return None

        r = records[0]
        return {
            "id": r.get("id", ""),
            "name": r.get("name", ""),
            "type": normalize_type(r.get("ts_type", ""), r.get("chunk_type", "")),
            "file_path": r.get("file_path", ""),
            "start_line": r.get("start_line", 0),
        }

    @staticmethod
    def _parse_json_field(value, default):
        """
        Parse a JSON string field, returning the default on failure.
        """
        if value is None:
            return default
        if isinstance(value, str):
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return default
        return value
