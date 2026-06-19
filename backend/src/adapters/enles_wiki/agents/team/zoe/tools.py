import hashlib
import json
import logging
from typing import Any

from src.adapters.enles_wiki.search_providers.base import (
    WebSearchProvider,
    CrawlProvider,
)

logger = logging.getLogger(__name__)


class ZoeTools:
    """Tools for Zoe external knowledge retrieval agent."""

    def __init__(
        self,
        search_primary: WebSearchProvider | None,
        search_fallback: WebSearchProvider | None = None,
        crawl_provider: CrawlProvider | None = None,
        generator: Any = None,
        redis_service: Any = None,
        cache_ttl: int = 86400,
        rate_limit_per_user: int = 20,
    ):
        self._primary = search_primary
        self._fallback = search_fallback
        self._crawl = crawl_provider
        self._generator = generator
        self._redis = redis_service
        self._cache_ttl = cache_ttl
        self._rate_limit_per_user = rate_limit_per_user

    async def web_search(self, query: str, count: int = 5, **kwargs) -> list[dict]:
        """Search the web with provider fallback.

        Args:
            query: Search query
            count: Maximum results

        Returns:
            List of result dicts with title, url, snippet, source
        """
        user_id = kwargs.get("user_id", "")
        if not await self.check_rate_limit(user_id):
            logger.warning("Rate limit exceeded for user %s", user_id)
            return []

        cached = await self._get_cached("search", query)
        if cached is not None:
            return cached

        results = []
        for provider in [self._primary, self._fallback]:
            if not provider:
                continue
            try:
                found = await provider.search(query, count)
                if found:
                    results = found
                    break
            except Exception as e:
                logger.warning("Provider %s failed: %s", provider.name, e)
                continue

        # Only cache non-empty results so transient provider failures
        # don't poison the cache for the full TTL.
        if results:
            await self._set_cached("search", query, results)
        return results

    async def crawl_url(self, url: str) -> dict:
        """Crawl and extract content from a single URL."""
        if not self._crawl:
            return {}
        return await self._crawl.crawl_url(url)

    async def crawl_docs(self, query: str, max_pages: int = 3) -> list[dict]:
        """Search and crawl multiple pages for documentation."""
        if not self._crawl:
            return []

        cached = await self._get_cached("crawl", query)
        if cached is not None:
            return cached

        results = await self._crawl.search_and_crawl(query, max_pages)
        if results:
            await self._set_cached("crawl", query, results)
        return results

    async def fact_check(self, claim: str, context: str = "") -> dict:
        """Verify a claim against search results using LLM.

        Args:
            claim: The claim to verify
            context: Additional context

        Returns:
            Dict with verdict, confidence, sources
        """
        search_results = await self.web_search(claim, count=5)
        if not search_results or not self._generator:
            return {"verdict": "unverifiable", "confidence": 0.0, "sources": []}

        results_text = "\n".join(
            f"- [{r.get('title', 'No title')}]({r.get('url', '')}): {r.get('snippet', '')}"
            for r in search_results[:5]
        )

        try:
            from src.adapters.enles_wiki.agents.team.zoe.prompts import (
                ZOE_FACT_CHECK_PROMPT,
            )
            from langchain_core.prompts import ChatPromptTemplate

            prompt = ChatPromptTemplate.from_messages([("user", ZOE_FACT_CHECK_PROMPT)])
            chain = prompt | self._generator._get_llm(profile_name="fast")
            response = await chain.ainvoke(
                {
                    "claim": claim,
                    "search_results": results_text,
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
            parsed["sources"] = [
                r.get("url", "") for r in search_results if r.get("url")
            ]
            return parsed
        except Exception as e:
            logger.warning("Fact check failed: %s", e)
            return {"verdict": "unverifiable", "confidence": 0.0, "sources": []}

    async def check_registry_versions(self, project_id: str, query: str = "") -> dict:
        """Fetch the latest versions of libraries.
        In a full implementation, this parses project_id's package.json/requirements.txt.
        For this prototype, it detects the package from the query and hits npmjs."""
        import httpx
        import re
        
        # Simple extraction for demonstration
        pkgs = []
        q_lower = query.lower()
        if "react" in q_lower:
            pkgs.append("react")
        if "next" in q_lower:
            pkgs.append("next")
        if "fastapi" in q_lower:
            pkgs.append("fastapi")
            
        if not pkgs:
            return {"error": "No recognizable packages found to check in the query."}
            
        versions = {}
        async with httpx.AsyncClient() as client:
            for pkg in pkgs:
                try:
                    if pkg in ["fastapi"]:
                        resp = await client.get(f"https://pypi.org/pypi/{pkg}/json", timeout=5)
                        if resp.status_code == 200:
                            versions[pkg] = resp.json()["info"]["version"]
                    else:
                        resp = await client.get(f"https://registry.npmjs.org/{pkg}/latest", timeout=5)
                        if resp.status_code == 200:
                            versions[pkg] = resp.json().get("version")
                except Exception:
                    pass
                    
        ecosystem = "pypi" if "fastapi" in pkgs else "npm"
        return {
            "ecosystem": ecosystem,
            "versions": versions
        }

    def format_external_context(
        self, search_results: list[dict], crawled_content: list[dict]
    ) -> str:
        """Format search results and crawled content into a single context string.

        Args:
            search_results: List of search result dicts
            crawled_content: List of crawled content dicts

        Returns:
            Formatted string for LLM context injection
        """
        parts = []
        for r in search_results[:10]:
            title = r.get("title", "No title")
            url = r.get("url", "")
            snippet = r.get("snippet", "")
            parts.append(f"### {title}\nSource: {url}\n{snippet}\n")

        for c in crawled_content[:5]:
            title = c.get("title", "No title")
            url = c.get("url", "")
            content = c.get("content", "")
            if len(content) > 3000:
                content = content[:3000] + "...(truncated)"
            parts.append(f"### {title}\nSource: {url}\n{content}\n")

        return "\n---\n".join(parts) if parts else ""

    async def check_rate_limit(self, user_id: str) -> bool:
        """Check if user has exceeded rate limit.

        Args:
            user_id: User identifier

        Returns:
            True if allowed, False if rate limited
        """
        if not self._redis or not user_id:
            return True
        try:
            key = f"zoe:ratelimit:{user_id}"
            count = await self._redis.client.incr(key)
            if count == 1:
                await self._redis.client.expire(key, 3600)
            return count <= self._rate_limit_per_user
        except Exception:
            return True

    async def _get_cached(self, prefix: str, query: str) -> list[dict] | None:
        if not self._redis:
            return None
        try:
            key = f"zoe:{prefix}:{hashlib.sha256(query.encode()).hexdigest()}"
            raw = await self._redis.client.get(key)
            if raw:
                return json.loads(raw)
        except Exception:
            pass
        return None

    async def _set_cached(self, prefix: str, query: str, data: list[dict]) -> None:
        if not self._redis:
            return
        try:
            key = f"zoe:{prefix}:{hashlib.sha256(query.encode()).hexdigest()}"
            await self._redis.client.set(key, json.dumps(data), ex=self._cache_ttl)
        except Exception:
            pass
