from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class RepoIndexRequest(BaseModel):
    repo_id: str = Field(..., description="ID của repo cần index")
    force: bool = False


class RepoCreate(BaseModel):
    name: str
    git_url: str
    default_branch: str = "main"


class RepoResponse(BaseModel):
    id: str
    name: str
    git_url: str
    default_branch: str
    status: str
    error_log: str | None
    local_path: str | None
    fingerprint: dict | None
    total_files: int
    processed_files: int
    progress: float
    last_commit_hash: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class IngestionJobLog(BaseModel):
    id: str
    job_type: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_log: Optional[str] = None

    class Config:
        from_attributes = True
