import uuid
from typing import Any

from pydantic import BaseModel

from libs.common import generate_uuid
from libs.datetime import get_now
from src.domain import Repo


class BaseEvent(BaseModel):
    event_id: str
    project_id: str
    timestamp: str
    retry_count: int
    correlation_id: str


class IngestionRequestedEvent(BaseEvent):
    """Initial event to trigger ingestion workflow"""

    user_id: str
    repo_url: str
    repo_name: str
    default_branch: str
    github_token: str
    language: str
    repo: Repo


class RepoCloneRequestedEvent(BaseEvent):
    repo_url: str
    token: str
    branch: str


class RepoCloneCompletedEvent(BaseEvent):
    local_path: str
    total_files: int
    commit_hash: str


class IngestionScanRequestedEvent(BaseEvent):
    project_path: str


class IngestionScanCompletedEvent(BaseEvent):
    files: list[str]
    total_files: int


class CodeParseRequestedEvent(BaseEvent):
    batch_id: str
    file_paths: list[str]
    language: str


class CodeParseCompletedEvent(BaseEvent):
    batch_id: str
    symbols: list[dict[str, Any]]
    parsed_files_count: int


class EmbeddingRequestedEvent(BaseEvent):
    batch_id: str
    symbols: list[dict[str, Any]]


class EmbeddingCompletedEvent(BaseEvent):
    batch_id: str
    embeddings: list[dict[str, Any]]  # [{symbol_id, vector}]
    embeddings_count: int


class IndexRequestedEvent(BaseEvent):
    batch_id: str
    symbols: list[dict[str, Any]]
    embeddings: list[dict[str, Any]]


class IndexCompletedEvent(BaseEvent):
    batch_id: str
    indexed_symbols_count: int
    neo4j_nodes_created: int
    qdrant_vectors_upserted: int


class IngestionCompletedEvent(BaseEvent):
    total_files_processed: int
    total_symbols_indexed: int
    duration_seconds: float
    status: str  # "success" | "partial" | "failed"


class ChatRequestedEvent(BaseEvent):
    query: str
    top_k: int
    user_id: str


class ChatCompletedEvent(BaseEvent):
    query: str
    answer: str
    sources: list[dict[str, Any]]
    duration_seconds: float


class FilesFilteredEvent(BaseEvent):
    project_path: str


class ErrorEvent(BaseEvent):
    error_type: str
    error_message: str
    error_details: dict[str, Any]
    failed_event: dict[str, Any]
    stage: str  # "clone" | "parse" | "embed" | "index" | "chat"


def create_base_event(project_id: str, correlation_id: str | None = None) -> BaseEvent:
    return BaseEvent(
        event_id=generate_uuid(),
        project_id=project_id,
        timestamp=get_now().isoformat(),
        retry_count=0,
        correlation_id=correlation_id or str(uuid.uuid4()),
    )
