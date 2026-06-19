import logging
from typing import List, Dict, Any

from src.app.enles_wiki.tools.code_search import CodeSearchTool
from src.adapters.storage.neo4j import Neo4jStorage
from src.app.enles_wiki.retriever import Retriever

logger = logging.getLogger(__name__)


class Neo4jCodeSearchTool(CodeSearchTool):
    def __init__(self, graph_storage: Neo4jStorage, retriever: Retriever):
        self._graph_storage = graph_storage
        self._retriever = retriever

    async def find_callers(
        self, project_id: str, function_name: str, limit: int = 20
    ) -> List[Dict[str, Any]]:
        try:
            query = f"""
            MATCH (caller)-[:CALLS]->(target)
            WHERE target.name CONTAINS $function_name
            AND target.project_id = $project_id
            RETURN caller.name as name, caller.file_path as file_path, 
                   caller.start_line as start_line, caller.end_line as end_line,
                   caller.node_id as node_id, labels(caller)[0] as type
            LIMIT {limit}
            """
            return await self._graph_storage.execute_query(
                query, {"function_name": function_name, "project_id": project_id}
            )
        except Exception as e:
            logger.error(f"Callers query failed: {e}")
            return []

    async def find_similar(
        self, project_id: str, function_name: str, top_k: int = 10
    ) -> List[Dict[str, Any]]:
        try:
            result = await self._retriever.retrieve(
                query=f"function {function_name}",
                top_k=top_k,
                project_id=project_id,
            )
            if result.is_ok():
                return [
                    {
                        "node_id": item.node_id,
                        "file_path": item.file_path,
                        "start_line": item.start_line,
                        "end_line": item.end_line,
                        "score": item.score,
                        "code_text": (
                            item.code_text[:200] + "..."
                            if len(item.code_text) > 200
                            else item.code_text
                        ),
                    }
                    for item in result.ok_value
                ]
            return []
        except Exception as e:
            logger.error(f"Similar search failed: {e}")
            return []

    async def search(
        self, project_id: str, query: str, top_k: int = 10
    ) -> List[Dict[str, Any]]:
        try:
            result = await self._retriever.retrieve(
                query=query,
                top_k=top_k,
                project_id=project_id,
            )
            if result.is_ok():
                return [
                    {
                        "node_id": item.node_id,
                        "name": item.metadata.get("name", ""),
                        "container": item.metadata.get("parent_context", ""),
                        "file_path": item.file_path,
                        "start_line": item.start_line,
                        "end_line": item.end_line,
                        "score": item.score,
                        "code_text": (
                            item.code_text[:200] + "..."
                            if len(item.code_text) > 200
                            else item.code_text
                        ),
                    }
                    for item in result.ok_value
                ]
            return []
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return []
