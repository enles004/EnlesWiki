from abc import ABC, abstractmethod
from typing import Any

from libs.result import Result, Error


class Orchestrator(ABC):
    @abstractmethod
    async def index_project(
        self,
        repo: Any,
        job: Any,
        github_token: str,
        incremental: bool = False,
        new_commit_hash: str | None = None,
    ) -> Result[dict, Error]:
        pass

    @abstractmethod
    async def clean_up(self) -> Result[None, Error]:
        pass
