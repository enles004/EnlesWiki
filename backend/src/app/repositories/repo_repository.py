from abc import ABC, abstractmethod

from src.domain.sql_models import Repo


class RepoRepository(ABC):
    @abstractmethod
    async def add(self, repo: Repo) -> None:
        pass

    @abstractmethod
    async def list_for_admin(
        self,
        search: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict], int]:
        """List all repos with owner and GitHub metadata for admin view."""
        pass

    @abstractmethod
    async def list_by_user(self, user_id: str) -> list[Repo]:
        pass

    @abstractmethod
    async def get_by_id(self, repo_id: str, user_id: str | None = None) -> Repo | None:
        pass

    @abstractmethod
    async def update_status(
        self, repo_id: str, status: str, error_log: str | None = None
    ) -> Repo | None:
        pass

    @abstractmethod
    async def update_local_path(self, repo_id: str, local_path: str) -> Repo | None:
        pass

    @abstractmethod
    async def delete_by_id(
        self, repo_id: str, user_id: str | None = None
    ) -> Repo | None:
        pass

    @abstractmethod
    async def delete_all_by_user(self, user_id: str) -> None:
        pass

    @abstractmethod
    async def update_fingerprint(self, repo_id: str, fingerprint: dict) -> Repo | None:
        pass

    @abstractmethod
    async def update_progress(
        self, repo_id: str, processed_files: int, total_files: int
    ) -> Repo | None:
        pass

    @abstractmethod
    async def validate_user_access(self, repo_id: str, user_id: str) -> bool:
        pass

    @abstractmethod
    async def list_active_indexing(self) -> list:
        """
        Repos currently being ingested (status pending→wiki_generating).

        Returns:
            List of Repo rows including progress fields
        """
        pass
