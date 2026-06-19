import logging
from motor.motor_asyncio import AsyncIOMotorDatabase
from src.app.repositories.wiki_doc_version_repository import WikiDocVersionRepository
from src.domain.wiki_doc import WikiDocVersion, WikiDocSection, WikiDocSectionContent
from libs.datetime import get_now

logger = logging.getLogger(__name__)


class MongoWikiDocVersionRepository(WikiDocVersionRepository):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db["wiki_doc_versions"]

    async def _ensure_index(self):
        await self.collection.create_index(
            [("repo_id", 1), ("version", -1)], unique=True
        )

    def _parse_section(self, item):
        children = [self._parse_section(c) for c in item.get("children", [])]
        return WikiDocSection(
            id=item["id"],
            title=item["title"],
            slug=item["slug"],
            order=item["order"],
            icon=item.get("icon", "file-text"),
            source=item.get("source", []),
            children=children,
        )

    def _serialize_section(self, s):
        return {
            "id": s.id,
            "title": s.title,
            "slug": s.slug,
            "order": s.order,
            "icon": s.icon,
            "source": s.source,
            "children": [self._serialize_section(c) for c in s.children],
        }

    def _to_domain(self, data):
        toc = [self._parse_section(item) for item in data.get("toc", [])]
        sections = {}
        for slug, sec_data in data.get("sections", {}).items():
            sections[slug] = WikiDocSectionContent(
                content_markdown=sec_data["content_markdown"],
                last_updated=sec_data.get("last_updated", get_now()),
                verified=sec_data.get("verified", False),
                faithfulness_score=sec_data.get("faithfulness_score", 0.0),
            )
        return WikiDocVersion(
            repo_id=data["repo_id"],
            version=data["version"],
            generated_at=data["generated_at"],
            toc=toc,
            sections=sections,
            content_hash=data.get("content_hash", ""),
        )

    async def get_versions(self, repo_id: str, limit: int = 10):
        await self._ensure_index()
        cursor = (
            self.collection.find({"repo_id": repo_id}).sort("version", -1).limit(limit)
        )
        results = []
        async for data in cursor:
            results.append(self._to_domain(data))
        return results

    async def get_version(self, repo_id: str, version: int):
        data = await self.collection.find_one({"repo_id": repo_id, "version": version})
        if not data:
            return None
        return self._to_domain(data)

    async def save_version(self, doc_version):
        await self._ensure_index()
        if doc_version.version == 0:
            latest = await self.get_latest_version(doc_version.repo_id)
            doc_version.version = (latest.version + 1) if latest else 1

        doc_dict = {
            "repo_id": doc_version.repo_id,
            "version": doc_version.version,
            "generated_at": doc_version.generated_at,
            "content_hash": doc_version.content_hash,
            "toc": [self._serialize_section(s) for s in doc_version.toc],
            "sections": {
                slug: {
                    "content_markdown": sec.content_markdown,
                    "last_updated": sec.last_updated,
                    "verified": sec.verified,
                    "faithfulness_score": sec.faithfulness_score,
                }
                for slug, sec in doc_version.sections.items()
            },
        }
        await self.collection.insert_one(doc_dict)

        count = await self.collection.count_documents({"repo_id": doc_version.repo_id})
        if count > 10:
            cutoff = doc_version.version - 9
            await self.collection.delete_many(
                {"repo_id": doc_version.repo_id, "version": {"$lt": cutoff}}
            )

    async def get_latest_version(self, repo_id):
        data = await self.collection.find_one(
            {"repo_id": repo_id}, sort=[("version", -1)]
        )
        if not data:
            return None
        return self._to_domain(data)

    async def delete_by_repo_id(self, repo_id: str) -> None:
        """Delete every stored wiki-doc version for a repository."""
        await self.collection.delete_many({"repo_id": repo_id})
