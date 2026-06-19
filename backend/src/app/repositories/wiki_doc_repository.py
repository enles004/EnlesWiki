from abc import ABC, abstractmethod
from libs.result import Result, Error
from src.domain.wiki_doc import WikiDoc


class WikiDocRepository(ABC):
    @abstractmethod
    async def get_by_repo_id(self, repo_id: str) -> WikiDoc | None:
        pass

    @abstractmethod
    async def upsert(self, repo_id: str, doc: WikiDoc) -> Result[WikiDoc, Error]:
        pass

    @abstractmethod
    async def delete_by_repo_id(self, repo_id: str) -> Result[None, Error]:
        pass

    @abstractmethod
    async def count_stats(self) -> dict:
        """Aggregate wiki doc counts for admin statistics.

        Returns:
            Dict with total_docs, total_sections, verified_sections and
            last_generated_at (None when no docs exist).
        """
        pass
