import logging

from src.adapters.services.http_client import HTTPClient
from src.adapters.enles_wiki.search_providers.base import CrawlProvider

logger = logging.getLogger(__name__)


class FirecrawlCrawlProvider(CrawlProvider):
    """Page crawl/extraction via Firecrawl REST API."""

    def __init__(self, http_client: HTTPClient, api_key: str):
        self._client = http_client
        self._api_key = api_key

    @property
    def name(self) -> str:
        return "firecrawl"

    async def crawl_url(self, url: str) -> dict:
        """Crawl and extract content from a single URL.

        Args:
            url: URL to crawl

        Returns:
            Dict with title, content, url, source keys
        """
        if not self._api_key:
            return {}
        try:
            async with self._client as client:
                result = await client.post(
                    endpoint="/v1/scrape",
                    body={"url": url, "formats": ["markdown"]},
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Content-Type": "application/json",
                    },
                )
            if result.is_err():
                logger.warning(
                    "Firecrawl crawl_url failed: %s", result.err_value.message
                )
                return {}

            data = result.ok_value.json()
            entry = data.get("data", data)
            md = entry.get("markdown", entry.get("content", ""))
            if len(md) > 50000:
                md = md[:50000]
            metadata = entry.get("metadata", {})
            return {
                "title": metadata.get("title", metadata.get("ogTitle", "")),
                "content": md,
                "url": url,
                "source": "firecrawl",
            }
        except Exception as e:
            logger.warning("Firecrawl crawl_url failed: %s", e)
            return {}

    async def search_and_crawl(self, query: str, max_pages: int = 3) -> list[dict]:
        """Search and crawl multiple pages via Firecrawl search endpoint.

        Args:
            query: Search query
            max_pages: Max pages to return

        Returns:
            List of dicts with title, content, url, source keys
        """
        if not self._api_key:
            return []
        try:
            async with self._client as client:
                result = await client.post(
                    endpoint="/v1/search",
                    body={
                        "query": query,
                        "limit": max_pages,
                        "scrapeOptions": {"formats": ["markdown"]},
                    },
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Content-Type": "application/json",
                    },
                )
            if result.is_err():
                logger.warning(
                    "Firecrawl search_and_crawl failed: %s",
                    result.err_value.message,
                )
                return []

            data = result.ok_value.json()
            items = []
            for entry in data.get("data", []):
                md = entry.get("markdown", entry.get("content", ""))
                if len(md) > 50000:
                    md = md[:50000]
                metadata = entry.get("metadata", {})
                items.append(
                    {
                        "title": metadata.get("title", metadata.get("ogTitle", "")),
                        "content": md,
                        "url": metadata.get(
                            "sourceURL", metadata.get("ogUrl", entry.get("url", ""))
                        ),
                        "source": "firecrawl",
                    }
                )
            return items[:10]
        except Exception as e:
            logger.warning("Firecrawl search_and_crawl failed: %s", e)
            return []
