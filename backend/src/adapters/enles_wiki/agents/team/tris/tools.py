import logging

from src.adapters.enles_wiki.agents.team.prompts.tris_summarize_prompt import (
    TRIS_SUMMARIZE_PROMPT,
)

logger = logging.getLogger(__name__)


class TrisTools:
    """Wiki documentation tools used by the Tris agent for knowledge retrieval."""

    def __init__(self, vector_storage, embedding_provider, generator):
        self._vector_storage = vector_storage
        self._embedding_provider = embedding_provider
        self._generator = generator

    async def search_wiki(
        self, query: str, project_id: str
    ) -> tuple[list[dict], list[str]]:
        """Search wiki docs via vector search and return chunks with section info.

        Args:
            query: The search query string.
            project_id: Target project identifier.

        Returns:
            Tuple of (raw search results, list of section heading identifiers).
        """
        collection_name = f"repo_{project_id}_docs"

        try:
            client = getattr(self._vector_storage, "_client", None)
            if client is None:
                return [], []
            if not client.collection_exists(collection_name):
                return [], []
        except Exception as e:
            logger.warning("Tris: Qdrant check failed: %s", e)
            return [], []

        embed_result = await self._embedding_provider.embed_query(query)
        if embed_result.is_err():
            return [], []

        query_vector = embed_result.ok_value

        try:
            results = await self._vector_storage.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=5,
            )
        except Exception as e:
            logger.warning("Tris: docs search failed: %s", e)
            return [], []

        if not results:
            return [], []

        return results, []

    async def summarize_docs(self, query: str, chunks_text: str) -> str:
        """Summarize doc chunks via LLM.

        Args:
            query: The original user query.
            chunks_text: Concatenated text chunks from wiki search.

        Returns:
            LLM-generated summary string, or empty string on failure.
        """
        prompt = TRIS_SUMMARIZE_PROMPT.format(query=query, chunks=chunks_text)

        try:
            gen_result = await self._generator.generate(
                query=prompt,
                name="plan",
                profile_name="fast",
            )
            return gen_result.ok_value.strip() if gen_result.is_ok() else ""
        except Exception as e:
            logger.warning("Tris: summarize failed: %s", e)
            return ""
