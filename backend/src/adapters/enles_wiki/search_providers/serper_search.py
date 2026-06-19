import logging

from src.adapters.services.http_client import HTTPClient
from src.adapters.enles_wiki.search_providers.base import WebSearchProvider

logger = logging.getLogger(__name__)


class SerperSearchProvider(WebSearchProvider):
    """Web search via Serper direct REST API."""

    def __init__(self, http_client: HTTPClient, api_key: str):
        self._client = http_client
        self._api_key = api_key

    @property
    def name(self) -> str:
        return "serper"

    async def search(self, query: str, count: int = 5) -> list[dict]:
        if not self._api_key:
            return []
        try:
            async with self._client as client:
                result = await client.post(
                    endpoint="/search",
                    body={"q": query, "num": count},
                    headers={"X-API-KEY": self._api_key},
                )
            if result.is_err():
                logger.warning("Serper search failed: %s", result.err_value.message)
                return []

            data = result.ok_value.json()
            items = []
            for r in data.get("organic", []):
                items.append(
                    {
                        "title": r.get("title", ""),
                        "url": r.get("link", ""),
                        "snippet": r.get("snippet", ""),
                        "source": "serper",
                    }
                )
            return items[:20]
        except Exception as e:
            logger.warning("Serper search failed: %s", e)
            return []
