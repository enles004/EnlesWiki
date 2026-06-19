import logging
from typing import List

import tiktoken
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from config import EmbeddingConfig
from libs.result import Error, Return, Result
from src.app.enles_wiki.provider import Provider

logger = logging.getLogger(__name__)


class OpenAIProvider(Provider):
    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self._client = None
        self._dimension = config.dimension
        self._max_tokens = 8191
        self._encoding = tiktoken.get_encoding("cl100k_base")
        self._embed_cache: dict[str, list[float]] = {}
        self._cache_max = 256

    def _get_client(self) -> AsyncOpenAI:
        if self._client is None:
            logger.info(
                f"Initializing AsyncOpenAI with base_url={self.config.api_base}"
            )
            self._client = AsyncOpenAI(
                api_key=self.config.api_key,
                base_url=self.config.api_base,
            )
        return self._client

    def _safe_text(self, text: str) -> str:
        tokens = self._encoding.encode(text)
        if len(tokens) > self._max_tokens:
            tokens = tokens[: self._max_tokens]
            return self._encoding.decode(tokens)
        return text

    async def embed_query(self, text: str) -> Result[List[float], Error]:
        if text in self._embed_cache:
            return Return.ok(self._embed_cache[text])

        result = await self._embed_query_uncached(text)

        if result.is_ok():
            if len(self._embed_cache) >= self._cache_max:
                first_key = next(iter(self._embed_cache))
                del self._embed_cache[first_key]
            self._embed_cache[text] = result.ok_value

        return result

    async def _embed_query_uncached(self, text: str) -> Result[List[float], Error]:
        try:
            safe_text = self._safe_text(text)
            client = self._get_client()
            response = await client.embeddings.create(
                input=[safe_text],
                model=self.config.model,
            )
            embedding = response.data[0].embedding
            return Return.ok(embedding)
        except Exception as e:
            logger.error(f"Embedding query failed. Error: {str(e)}")
            if hasattr(e, "response"):
                logger.error(f"Response status: {e.response.status_code}")
                logger.error(f"Response body: {e.response.text}")
            return Return.err(
                Error(
                    code="embedding_error",
                    message="Failed to embed query",
                    reason=str(e),
                )
            )

    async def embed_documents(
        self, texts: List[str]
    ) -> Result[List[List[float]], Error]:
        try:
            safe_texts = [self._safe_text(t) for t in texts]
            batch_size = self.config.batch_size
            all_embeddings = []
            client = self._get_client()

            for i in range(0, len(safe_texts), batch_size):
                batch = safe_texts[i : i + batch_size]
                response = await client.embeddings.create(
                    input=batch,
                    model=self.config.model,
                )
                embeddings = [data.embedding for data in response.data]
                all_embeddings.extend(embeddings)

            return Return.ok(all_embeddings)
        except Exception as e:
            logger.error(f"Embedding documents failed: {e}")
            return Return.err(
                Error(
                    code="embedding_error",
                    message="Failed to embed documents",
                    reason=str(e),
                )
            )

    async def get_dimension(self) -> Result[int, Error]:
        return Return.ok(self._dimension)

    async def close(self) -> None:
        """Close the underlying AsyncOpenAI/httpx client within the active loop.

        Must be awaited before the event loop ends; otherwise httpx's finalizer
        tries to close its connection pool on a dead loop ("Event loop is closed").
        """
        if self._client is not None:
            try:
                await self._client.close()
            finally:
                self._client = None
