"""
Ingestion Agent Interface (Port) - Domain Layer

Định nghĩa interface cho Ingestion Agent - agents chịu trách nhiệm
index code từ repository vào database.
"""

from pydantic import BaseModel

from src.app.enles_wiki.agents import BaseAgent, AgentState
from libs.result import Result, Error
from src.domain import Repo


class Repository(BaseModel):
    project_id: str
    repo_full_name: str
    token: str
    branch: str


class IngestionState(AgentState):
    user_id: str
    repo: Repository
    project_path: str
    language: str
    correlation_id: str | None
    files_to_process: list[str]
    metadata_files: list[str]
    current_batch: list[str]
    parsed_symbols: list[dict]
    embeddings: list[tuple[str, list[float]]]
    retry_count: int
    total_files: int
    processed_files: int
    status: str
    project_fingerprint: dict | None = None
    file_summaries: dict[str, str] = {}
    stats: dict = {}
    incremental: bool = False
    new_commit_hash: str | None = None
    old_commit_hash: str | None = None


class IngestionAgent(BaseAgent):
    async def cleanup(self) -> Result[None, Error]:
        pass

    async def execute(
        self,
        user_id: str,
        repo: Repo,
        github_token: str,
        correlation_id: str | None = None,
        incremental: bool = False,
        new_commit_hash: str | None = None,
    ) -> Result[dict, Error]:
        pass
