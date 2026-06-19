import logging
from typing import Dict, Any, List

from src.app.enles_wiki.tools.project_analysis import ProjectAnalysisTool
from src.adapters.storage.neo4j import Neo4jStorage
from src.app.enles_wiki.generator import Generator
from src.app.services.graph_traversal_service import GraphTraversalService

logger = logging.getLogger(__name__)


class StandardProjectAnalysisTool(ProjectAnalysisTool):
    def __init__(
        self,
        graph_storage: Neo4jStorage,
        generator: Generator,
        graph_tool: GraphTraversalService,
    ):
        self._graph_storage = graph_storage
        self._generator = generator
        self._graph_tool = graph_tool

    async def generate_overview(
        self,
        project_id: str,
        project_metadata: Dict[str, Any],
        language: str = "English",
    ) -> Dict[str, Any]:
        try:
            repo_name = project_metadata.get("repo_name", "Project")
            repo_status = project_metadata.get("repo_status", "unknown")
            fingerprint = project_metadata.get("fingerprint", {})

            # Fetch file structure from Neo4j
            file_structure_context = "No file structure information available."
            try:
                file_query = """
                MATCH (n:module_summary)
                WHERE n.project_id = $project_id
                RETURN DISTINCT n.file_path as file_path
                LIMIT 500
                """
                file_nodes = await self._graph_storage.query(
                    file_query, {"project_id": project_id}
                )
                if file_nodes:
                    file_structure_context = "\n".join(
                        [str(n.get("file_path")) for n in file_nodes]
                    )
            except Exception as fe:
                logger.error(f"Failed to fetch file structure: {fe}")

            context = (
                f"Project name: {repo_name}\n"
                f"Fingerprint description: {fingerprint}\n"
                f"Status: {repo_status}\n"
                f"Actual file structure:\n{file_structure_context}\n"
            )

            query = (
                f"Generate an Onboarding Overview report for the project {repo_name}."
            )
            result = await self._generator.generate(
                query=query, language=language, context=context, name="overview"
            )

            if result.is_ok():
                return {"answer": result.ok_value}
            else:
                return {
                    "answer": "Error generating project overview.",
                    "error": str(result.err_value),
                }

        except Exception as e:
            logger.error(f"Generate overview failed: {e}")
            return {"answer": f"System error: {str(e)}"}

    async def analyze_architecture(self, project_id: str, query: str) -> Dict[str, Any]:
        try:
            # Check if circular dependency check is requested
            lower_query = query.lower()
            if any(k in lower_query for k in ["circular", "cycle"]):
                cycles = await self._graph_tool.find_circular_dependencies(project_id)
                return {"architecture": cycles, "type": "circular"}
            else:
                dep_matrix = await self._graph_tool.analyze_module_dependencies(
                    project_id
                )
                context = f"Dependency Matrix (Caller Module -> Callee Module: Count):\n{dep_matrix}\n"
                prompt = f"The user asks: '{query}'. Analyze the dependency modules data above and answer the question about the project architecture. Comment on layer separation if applicable."

                result = await self._generator.generate(
                    prompt, context=context, name="arch_analysis"
                )
                if result.is_ok():
                    return {
                        "architecture": [],
                        "type": "analysis",
                        "analysis": result.ok_value,
                    }
                else:
                    return {
                        "architecture": [],
                        "message": "Unable to perform automatic architecture analysis at this time.",
                    }
        except Exception as e:
            logger.error(f"Architecture analysis failed: {e}")
            return {"architecture": [], "error": str(e)}
