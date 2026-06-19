from typing import List

from langchain_core.embeddings import Embeddings
from openai import AsyncOpenAI

from config import EmbeddingConfig


class ProxyEmbeddings(Embeddings):
    def __init__(self, config: EmbeddingConfig):
        self._config = config
        self._client = AsyncOpenAI(
            api_key=config.api_key,
            base_url=config.api_base,
        )

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self.aembed_documents(texts))

    def embed_query(self, text: str) -> List[float]:
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self.aembed_query(text))

    async def aembed_documents(self, texts: List[str]) -> List[List[float]]:
        response = await self._client.embeddings.create(
            input=texts,
            model=self._config.model,
        )
        return [d.embedding for d in response.data]

    async def aembed_query(self, text: str) -> List[float]:
        response = await self._client.embeddings.create(
            input=[text],
            model=self._config.model,
        )
        return response.data[0].embedding
