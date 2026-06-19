from libs.datetime import get_now

from motor.motor_asyncio import AsyncIOMotorDatabase
from libs.result import Result, Error, Return
from src.app.repositories.wiki_doc_repository import WikiDocRepository
from src.domain.wiki_doc import WikiDoc, WikiDocSection, WikiDocSectionContent


class MongoWikiDocRepository(WikiDocRepository):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db["wiki_docs"]

    async def get_by_repo_id(self, repo_id: str) -> WikiDoc | None:
        data = await self.collection.find_one({"repo_id": repo_id})
        if not data:
            return None

        toc = []

        def parse_section(item):
            children = [parse_section(c) for c in item.get("children", [])]
            return WikiDocSection(
                id=item["id"],
                title=item["title"],
                slug=item["slug"],
                order=item["order"],
                icon=item.get("icon", "file-text"),
                source=item.get("source", []),
                children=children,
            )

        for item in data.get("toc", []):
            toc.append(parse_section(item))

        sections = {}
        for slug, sec_data in data.get("sections", {}).items():
            sections[slug] = WikiDocSectionContent(
                content_markdown=sec_data["content_markdown"],
                last_updated=sec_data.get("last_updated", get_now()),
                verified=sec_data.get("verified", False),
                faithfulness_score=sec_data.get("faithfulness_score", 0.0),
                external_sources=sec_data.get("external_sources") or [],
            )

        return WikiDoc(
            repo_id=data["repo_id"],
            generated_at=data["generated_at"],
            commit_sha=data.get("commit_sha", ""),
            toc=toc,
            sections=sections,
        )

    async def upsert(self, repo_id: str, doc: WikiDoc) -> Result[WikiDoc, Error]:
        try:

            def serialize_section(s):
                return {
                    "id": s.id,
                    "title": s.title,
                    "slug": s.slug,
                    "order": s.order,
                    "icon": s.icon,
                    "source": s.source,
                    "children": [serialize_section(c) for c in s.children],
                }

            doc_dict = {
                "repo_id": doc.repo_id,
                "generated_at": doc.generated_at,
                "commit_sha": doc.commit_sha,
                "toc": [serialize_section(s) for s in doc.toc],
                "sections": {
                    slug: {
                        "content_markdown": sec.content_markdown,
                        "last_updated": sec.last_updated,
                        "verified": sec.verified,
                        "faithfulness_score": sec.faithfulness_score,
                        "external_sources": sec.external_sources,
                    }
                    for slug, sec in doc.sections.items()
                },
            }

            await self.collection.update_one(
                {"repo_id": repo_id},
                {"$set": doc_dict},
                upsert=True,
            )
            return Return.ok(doc)
        except Exception as e:
            return Return.err(Error(f"Failed to upsert wiki doc: {e}"))

    async def delete_by_repo_id(self, repo_id: str) -> Result[None, Error]:
        try:
            await self.collection.delete_one({"repo_id": repo_id})
            return Return.ok(None)
        except Exception as e:
            return Return.err(Error(f"Failed to delete wiki doc: {e}"))

    async def count_stats(self) -> dict:
        empty = {
            "total_docs": 0,
            "total_sections": 0,
            "verified_sections": 0,
            "last_generated_at": None,
        }
        pipeline = [
            {
                "$project": {
                    "generated_at": 1,
                    "section_entries": {
                        "$objectToArray": {"$ifNull": ["$sections", {}]}
                    },
                }
            },
            {
                "$project": {
                    "generated_at": 1,
                    "sections_count": {"$size": "$section_entries"},
                    "verified_count": {
                        "$size": {
                            "$filter": {
                                "input": "$section_entries",
                                "as": "s",
                                "cond": {"$eq": ["$$s.v.verified", True]},
                            }
                        }
                    },
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total_docs": {"$sum": 1},
                    "total_sections": {"$sum": "$sections_count"},
                    "verified_sections": {"$sum": "$verified_count"},
                    "last_generated_at": {"$max": "$generated_at"},
                }
            },
        ]
        rows = await self.collection.aggregate(pipeline).to_list(length=1)
        if not rows:
            return empty
        row = rows[0]
        return {
            "total_docs": row.get("total_docs", 0),
            "total_sections": row.get("total_sections", 0),
            "verified_sections": row.get("verified_sections", 0),
            "last_generated_at": row.get("last_generated_at"),
        }
