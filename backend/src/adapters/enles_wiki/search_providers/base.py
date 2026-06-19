from abc import ABC, abstractmethod


class WebSearchProvider(ABC):
    """Abstract web search provider."""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    async def search(self, query: str, count: int = 5) -> list[dict]:
        """Search the web.

        Args:
            query: Search query
            count: Max results

        Returns:
            List of dicts with title, url, snippet, source keys
        """
        pass


class CrawlProvider(ABC):
    """Abstract page crawl/extraction provider."""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    async def crawl_url(self, url: str) -> dict:
        """Crawl and extract content from a single URL.

        Args:
            url: URL to crawl

        Returns:
            Dict with title, content, url, source keys
        """
        pass

    @abstractmethod
    async def search_and_crawl(self, query: str, max_pages: int = 3) -> list[dict]:
        """Search and crawl multiple pages.

        Args:
            query: Search query
            max_pages: Max pages to crawl

        Returns:
            List of dicts with title, content, url, source keys
        """
        pass
