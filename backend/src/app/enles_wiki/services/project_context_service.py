import dataclasses
import json
import logging
from typing import Optional, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from src.adapters.repositories.repo_repository import RepoRepository
from src.domain.wiki_doc import WikiDoc
from src.domain.project_fingerprint import ProjectFingerprint

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 3600
CACHE_PREFIX = "project_context"


class ProjectContextService:
    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        wiki_doc_repo,
        redis_service=None,
        cache_ttl: int = CACHE_TTL_SECONDS,
    ):
        self._session_factory = session_factory
        self._wiki_doc_repo = wiki_doc_repo
        self._redis = redis_service
        self._cache_ttl = cache_ttl

    async def get_project_context(self, project_id: str) -> str:
        cached = await self._try_cache(project_id)
        if cached is not None:
            return cached

        context = await self._build_context(project_id)
        await self._set_cache(project_id, context)
        return context

    async def _try_cache(self, project_id: str) -> Optional[str]:
        if not self._redis:
            return None
        try:
            raw = await self._redis.get(f"{CACHE_PREFIX}:{project_id}")
            if raw:
                return raw
        except Exception as e:
            logger.warning("Project context cache read failed: %s", e)
        return None

    async def _set_cache(self, project_id: str, context: str):
        if not self._redis:
            return
        try:
            await self._redis.set(
                f"{CACHE_PREFIX}:{project_id}",
                context,
                expire_seconds=self._cache_ttl,
            )
        except Exception as e:
            logger.warning("Project context cache write failed: %s", e)

    async def _build_context(self, project_id: str) -> str:
        parts = []

        fingerprint = await self._fetch_fingerprint(project_id)
        if fingerprint:
            parts.append(fingerprint)

        wiki_overview = await self._fetch_wiki_overview(project_id)
        if wiki_overview:
            parts.append(wiki_overview)

        return "\n\n".join(parts)

    async def _fetch_fingerprint(self, project_id: str) -> Optional[str]:
        session = self._session_factory()
        try:
            repo_repo = RepoRepository(session)
            repo = await repo_repo.get_by_id(project_id)
            if not repo:
                logger.debug("No repo found for project_id=%s", project_id)
                return None

            raw = repo.fingerprint
            if not raw:
                return f"## PROJECT OVERVIEW\n- **Name**: {repo.name}"

            if isinstance(raw, str):
                raw = json.loads(raw)
            known_fields = {f.name for f in dataclasses.fields(ProjectFingerprint)}
            filtered = {k: v for k, v in raw.items() if k in known_fields}
            fp = ProjectFingerprint(**filtered)

            lines = [f"## PROJECT OVERVIEW\n- **Name**: {repo.name}"]
            if fp.primary_language:
                lines.append(f"- **Primary language**: {fp.primary_language}")
            if fp.languages:
                lang_summary = ", ".join(
                    f"{lang}" for lang in sorted(fp.languages.keys())
                )
                lines.append(f"- **Languages**: {lang_summary}")
            if fp.frameworks:
                lines.append(f"- **Frameworks**: {', '.join(fp.frameworks[:10])}")
            if fp.libraries:
                lines.append(f"- **Key libraries**: {', '.join(fp.libraries[:15])}")
            if fp.entry_points:
                lines.append(f"- **Entry points**: {', '.join(fp.entry_points)}")
            if fp.patterns:
                lines.append(f"- **Patterns**: {', '.join(fp.patterns[:8])}")

            return "\n".join(lines)
        except Exception as e:
            logger.warning("Failed to fetch fingerprint for %s: %s", project_id, e)
            return None
        finally:
            await session.close()

    _WIKI_SECTION_PRIORITY = [
        "overview",
        "architecture",
        "getting-started",
        "project-structure",
    ]

    async def _fetch_wiki_overview(self, project_id: str) -> Optional[str]:
        try:
            doc: Optional[WikiDoc] = await self._wiki_doc_repo.get_by_repo_id(
                project_id
            )
            if not doc:
                return None

            parts = []
            total_len = 0
            max_chars = 3000

            for slug in self._WIKI_SECTION_PRIORITY:
                section = doc.sections.get(slug)
                if not section or not section.content_markdown:
                    continue
                content = section.content_markdown.strip()
                if not content:
                    continue

                label = slug.replace("-", " ").title()
                available = max_chars - total_len
                if len(content) > available:
                    content = content[:available] + "..."

                parts.append(f"### Wiki: {label}\n{content}")
                total_len += len(content)
                if total_len >= max_chars:
                    break

            if not parts:
                return None

            return "\n\n".join(parts)

        except Exception as e:
            logger.warning(
                "Failed to fetch wiki overview for %s: %s", project_id, e
            )
            return None
