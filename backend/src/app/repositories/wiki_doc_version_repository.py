from abc import ABC, abstractmethod
from src.domain.wiki_doc import WikiDocVersion


class WikiDocVersionRepository(ABC):
    @abstractmethod
    async def get_versions(self, repo_id: str, limit: int = 10) -> list[WikiDocVersion]:
        pass

    @abstractmethod
    async def get_version(self, repo_id: str, version: int) -> WikiDocVersion | None:
        pass

    @abstractmethod
    async def save_version(self, doc_version: WikiDocVersion) -> None:
        pass

    @abstractmethod
    async def get_latest_version(self, repo_id: str) -> WikiDocVersion | None:
        pass
