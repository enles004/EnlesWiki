from abc import ABC, abstractmethod
from dataclasses import dataclass

from result import Result

from libs.result import Error


@dataclass
class GitHubUserInfo:
    username: str
    email: str | None
    id: int


class GitHub(ABC):
    @abstractmethod
    async def exchange_oauth_code(self, code: str) -> Result[str, Error]:
        """Exchange an OAuth authorization code for an access token."""
        pass

    @abstractmethod
    async def verify_token_and_get_user(
        self, token: str
    ) -> Result[GitHubUserInfo | None, Error]:
        pass

    @abstractmethod
    async def get_all_repositories(self, token: str) -> Result[list[dict], Error]:
        pass

    @abstractmethod
    async def get_repository(
        self, token: str, repo_full_name: str
    ) -> Result[dict, Error]:
        pass

    @abstractmethod
    async def clone(
        self, token: str, repo_full_name: str, branch: str = "main"
    ) -> Result[str, Error]:
        pass

    @abstractmethod
    async def get_diff(
        self, path: str, old_hash: str, new_hash: str
    ) -> Result[tuple[list[str], list[str]], Error]:
        pass

    @abstractmethod
    async def get_current_hash(self, path: str) -> Result[str, Error]:
        pass

    @abstractmethod
    async def get_latest_remote_hash(
        self, token: str, repo_full_name: str, branch: str = "main"
    ) -> Result[str, Error]:
        pass

    @abstractmethod
    async def get_file_contents(
        self, token: str, repo_full_name: str, file_path: str, ref: str = "main"
    ) -> Result[str, Error]:
        """Fetch raw file contents from a GitHub repository."""
        pass
