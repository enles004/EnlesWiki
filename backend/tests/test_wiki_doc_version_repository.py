import sys
import os
import pytest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import MagicMock
from src.domain.wiki_doc import WikiDocVersion, WikiDocSection, WikiDocSectionContent
from src.adapters.repositories.mongo_wiki_doc_version_repository import (
    MongoWikiDocVersionRepository,
)


class FakeCollection:
    def __init__(self):
        self.docs = []

    def _matches(self, doc, query):
        for k, v in query.items():
            if k not in doc:
                return False
            if isinstance(v, dict):
                for op, val in v.items():
                    if op == "$lt" and not (doc[k] < val):
                        return False
            elif doc[k] != v:
                return False
        return True

    async def find_one(self, query, sort=None):
        matching = [d for d in self.docs if self._matches(d, query)]
        if not matching:
            return None
        if sort:
            for key, direction in reversed(sort):
                matching.sort(key=lambda d: d.get(key, 0), reverse=(direction == -1))
        return matching[0]

    async def insert_one(self, doc):
        self.docs.append(doc)

    def find(self, query):
        matching = [d for d in self.docs if self._matches(d, query)]
        return FakeCursor(matching)

    async def count_documents(self, query):
        return sum(1 for d in self.docs if self._matches(d, query))

    async def delete_many(self, query):
        self.docs = [d for d in self.docs if not self._matches(d, query)]

    async def create_index(self, *args, **kwargs):
        pass


class FakeCursor:
    def __init__(self, docs):
        self.docs = list(docs)

    def sort(self, key, direction):
        self.docs.sort(key=lambda d: d.get(key, 0), reverse=(direction == -1))
        return self

    def limit(self, n):
        self.docs = self.docs[:n]
        return self

    def __aiter__(self):
        self._iter = iter(self.docs)
        return self

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration


class TestWikiDocVersionRepository:
    def setup_method(self):
        self.fake_db = MagicMock()
        self.fake_collection = FakeCollection()
        self.repo = MongoWikiDocVersionRepository(db=self.fake_db)
        self.repo.collection = self.fake_collection

    @pytest.mark.anyio
    async def test_save_auto_increments_version(self):
        v = WikiDocVersion(
            repo_id="repo-1",
            version=0,
            generated_at=datetime.now(timezone.utc),
            toc=[],
            sections={},
            content_hash="abc",
        )
        await self.repo.save_version(v)
        assert v.version == 1

        v2 = WikiDocVersion(
            repo_id="repo-1",
            version=0,
            generated_at=datetime.now(timezone.utc),
            toc=[],
            sections={},
            content_hash="def",
        )
        await self.repo.save_version(v2)
        assert v2.version == 2

    @pytest.mark.anyio
    async def test_get_latest_version(self):
        for i in range(3):
            v = WikiDocVersion(
                repo_id="repo-1",
                version=i + 1,
                generated_at=datetime.now(timezone.utc),
                toc=[],
                sections={},
            )
            await self.repo.save_version(v)
        latest = await self.repo.get_latest_version("repo-1")
        assert latest.version == 3

    @pytest.mark.anyio
    async def test_get_versions_returns_limited(self):
        for i in range(5):
            v = WikiDocVersion(
                repo_id="repo-1",
                version=i + 1,
                generated_at=datetime.now(timezone.utc),
                toc=[],
                sections={},
            )
            await self.repo.save_version(v)
        versions = await self.repo.get_versions("repo-1", limit=3)
        assert len(versions) == 3
        assert versions[0].version == 5

    @pytest.mark.anyio
    async def test_get_version_returns_specific(self):
        v = WikiDocVersion(
            repo_id="repo-1",
            version=1,
            generated_at=datetime.now(timezone.utc),
            toc=[],
            sections={
                "overview": WikiDocSectionContent(
                    content_markdown="# Hello",
                    last_updated=datetime.now(timezone.utc),
                )
            },
        )
        await self.repo.save_version(v)
        result = await self.repo.get_version("repo-1", 1)
        assert result is not None
        assert "overview" in result.sections
