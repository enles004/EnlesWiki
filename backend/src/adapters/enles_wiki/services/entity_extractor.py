import json
import logging
import asyncio
from typing import Any, Optional, List

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from config import LLMConfig
from libs.result import Result, Error, Return
from src.adapters.storage.neo4j import Neo4jStorage

from src.adapters.enles_wiki.prompts.entity_extractor_prompt import ENTITY_EXTRACTOR_PROMPT

from src.app.enles_wiki.tools.code_search import CodeSearchTool

logger = logging.getLogger(__name__)


class EntityExtractor:
    """Extract entities from user queries using LLM with codebase context."""

    def __init__(
        self,
        llm_config: LLMConfig,
        graph_storage: Neo4jStorage,
        code_search_tool: CodeSearchTool,
    ):
        self.llm = ChatOpenAI(
            model=llm_config.model,
            temperature=0.0,  # Low temperature for consistent extraction
            api_key=llm_config.api_key if hasattr(llm_config, "api_key") else None,
            base_url=llm_config.api_base if hasattr(llm_config, "api_base") else None,
        )
        self._graph_storage = graph_storage
        self._code_search_tool = code_search_tool
        self._function_cache: dict[str, list[str]] = {}  # project_id -> list of functions

    async def _get_candidate_functions(
        self, project_id: str, query: str, max_functions: int = 20
    ) -> list[str]:
        """Get list of relevant function names using semantic search."""
        search_results = await self._code_search_tool.search(
            project_id=project_id, query=query, top_k=max_functions
        )
        
        candidates = []
        for item in search_results:
            name = item.get("name")
            container = item.get("container")
            if name:
                if container:
                    candidates.append(f"{container}.{name}")
                else:
                    candidates.append(name)
        
        # Deduplicate while preserving order
        return list(dict.fromkeys(candidates))

    async def extract(
        self,
        query: str,
        intent: str,
        project_id: str,
        max_retries: int = 2,
    ) -> Result[dict, Error]:

        available_functions = await self._get_candidate_functions(project_id, query)

        if not available_functions:
            logger.warning(f"No candidate functions found for query in project {project_id}")

        functions_str = ", ".join(available_functions[:50])
        if len(available_functions) > 50:
            functions_str += f" ... (and {len(available_functions) - 50} more)"

        prompt = ChatPromptTemplate.from_messages([("user", ENTITY_EXTRACTOR_PROMPT)])

        for attempt in range(max_retries):
            try:
                chain = prompt | self.llm
                response = await chain.ainvoke(
                    {
                        "query": query,
                        "intent": intent,
                        "available_functions": functions_str,
                    }
                )
                content = response.content.strip()

                if content.startswith("```json"):
                    content = content[7:]
                if content.startswith("```"):
                    content = content[3:]
                if content.endswith("```"):
                    content = content[:-3]

                parsed = json.loads(content.strip())

                entities = {k: v for k, v in parsed.items() if v is not None and k != "reasoning"}

                logger.info(f"Extracted entities: {entities.get('reasoning', 'N/A')}")
                return Return.ok(entities)

            except json.JSONDecodeError as e:
                logger.warning(f"JSON decode error attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    return Return.err(
                        Error(code="json_error", message=f"Failed to parse LLM response: {e}")
                    )
                await asyncio.sleep(0.5)

            except Exception as e:
                logger.error(f"Entity extraction error: {e}")
                if attempt == max_retries - 1:
                    return Return.err(
                        Error(code="extraction_error", message=str(e))
                    )
                await asyncio.sleep(0.5)

        return Return.ok({})

    def invalidate_cache(self, project_id: Optional[str] = None) -> None:
        if project_id:
            self._function_cache.pop(project_id, None)
        else:
            self._function_cache.clear()
