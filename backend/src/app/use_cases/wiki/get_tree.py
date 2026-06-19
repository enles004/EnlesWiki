import logging
from dataclasses import dataclass, field

from libs.result import Error, Result, Return
from src.app.enles_wiki.graph import Graph
from src.app.services.unit_of_work import UnitOfWork
from src.app.use_cases.wiki.type_mapping import normalize_type

logger = logging.getLogger(__name__)

TREE_CYPHER = """
MATCH (n {project_id: $project_id})
WHERE n.chunk_type IN ['class', 'function', 'method']
RETURN n.file_path AS file_path,
       collect({id: n.id, name: n.name, type: n.chunk_type, ts_type: n.type, start_line: n.start_line}) AS entities
ORDER BY n.file_path
"""


@dataclass
class GetTreeCommand:
    user_id: str
    repo_id: str


@dataclass
class GetTreeResult:
    repo_id: str
    repo_name: str
    tree: list[dict]


class GetTreeUseCase:
    """
    Build a nested file tree of code entities for a repository.

    Queries Neo4j for all entities grouped by file, then constructs
    a hierarchical directory tree. Also resolves the repo display name
    via the SQL database.
    """

    def __init__(self, graph: Graph, unit_of_work: UnitOfWork):
        self.graph = graph
        self.unit_of_work = unit_of_work

    async def execute(self, command: GetTreeCommand) -> Result[GetTreeResult, Error]:
        repo_name = await self._resolve_repo_name(command.user_id, command.repo_id)
        if repo_name is None:
            repo_name = command.repo_id

        records = await self.graph.query(TREE_CYPHER, {"project_id": command.repo_id})
        tree = self._build_tree(records)

        return Return.ok(
            GetTreeResult(
                repo_id=command.repo_id,
                repo_name=repo_name,
                tree=tree,
            )
        )

    async def _resolve_repo_name(self, user_id: str, repo_id: str) -> str | None:
        """
        Look up the repository display name via SQL.

        Returns None when the repo or user-github link cannot be found.
        """
        try:
            async with self.unit_of_work as uow:
                ug_result = await uow.user_github_repository.find_by_user_id(user_id)
                if ug_result.is_err() or not ug_result.ok_value:
                    return None
                repo = await uow.repo_repository.get_by_id(
                    repo_id, ug_result.ok_value.id
                )
                return repo.name if repo else None
        except Exception:
            logger.exception("Failed to resolve repo name for %s", repo_id)
            return None

    def _build_tree(self, records: list[dict]) -> list[dict]:
        """
        Convert flat file-path records into a nested directory tree.
        """
        root: list[dict] = []
        path_to_node: dict[str, dict] = {}

        for record in records:
            file_path = record.get("file_path", "")
            if not file_path:
                continue

            entities = [
                {
                    "id": e.get("id", ""),
                    "name": e.get("name", ""),
                    "type": normalize_type(e.get("ts_type", ""), e.get("type", "")),
                    "file_path": file_path,
                    "start_line": e.get("start_line", 0),
                }
                for e in record.get("entities", [])
            ]

            parts = [p for p in file_path.split("/") if p]
            current_children = root
            current_path = ""

            for i, part in enumerate(parts):
                current_path = f"{current_path}/{part}" if current_path else part
                is_last = i == len(parts) - 1

                if current_path not in path_to_node:
                    if is_last:
                        node = {
                            "path": current_path,
                            "type": "file",
                            "children": None,
                            "entities": entities,
                        }
                    else:
                        node = {
                            "path": current_path,
                            "type": "directory",
                            "children": [],
                            "entities": None,
                        }
                    path_to_node[current_path] = node
                    current_children.append(node)

                if not is_last:
                    current_children = path_to_node[current_path]["children"]

        return root
