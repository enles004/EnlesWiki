from datetime import datetime

from sqlalchemy import UniqueConstraint, JSON, Column
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from libs.common import generate_uuid
from libs.datetime import get_now
from src.domain.models import RepoStatus, JobStatus


class BaseModel(SQLModel):
    class Config:
        arbitrary_types_allowed = True


class User(BaseModel, table=True):
    __tablename__ = "users"

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, description="ID", max_length=32
    )
    username: str = Field(max_length=64, unique=True, description="Username")
    email: str = Field(
        max_length=128, unique=True, index=True, description="Email address"
    )
    hashed_password: str = Field(max_length=128, description="Hashed password")
    role: str = Field(default="user", description="Role: user | admin")
    active: bool = Field(default=True, description="Indicates if the user is active")
    avatar_url: str | None = Field(
        default=None, max_length=512, description="Avatar image URL"
    )
    created_at: datetime = Field(
        default_factory=get_now, description="Thời điểm tạo user"
    )
    updated_at: datetime = Field(
        default_factory=get_now, description="Thời điểm cập nhật gần nhất"
    )


class UserGithub(BaseModel, table=True):
    __tablename__ = "user_github"

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, description="ID", max_length=32
    )
    user_id: str = Field(foreign_key="users.id", index=True, description="ID của user")
    github_username: str = Field(
        max_length=64, description="GitHub username", unique=True
    )
    github_email: str | None = Field(
        default=None, max_length=128, description="GitHub email"
    )
    github_token: str = Field(max_length=256, description="GitHub access token")
    github_refresh_token: str | None = Field(
        default=None, max_length=256, description="GitHub refresh token"
    )
    repos_synced_at: datetime | None = Field(
        default=None, description="Thời điểm sync repos từ GitHub gần nhất"
    )
    created_at: datetime = Field(
        default_factory=get_now, description="Thời điểm tạo record"
    )
    updated_at: datetime = Field(
        default_factory=get_now, description="Thời điểm cập nhật gần nhất"
    )


class Repo(BaseModel, table=True):
    __tablename__ = "repos"

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, index=True, max_length=32
    )
    user_id: str = Field(
        foreign_key="user_github.id", description="ID của user github sở hữu repo"
    )
    name: str = Field(index=True, description="Tên hiển thị cho repo")
    git_url: str = Field(description="Git clone URL (HTTP/SSH)")
    default_branch: str = Field(default="main")
    status: str = Field(
        default=RepoStatus.not_indexed,
        description="Trạng thái ingestion: not_indexed | pending | cloning | scanning | processing | indexing | indexed | completed | failed",
        index=True,
    )
    local_path: str | None = Field(
        default=None,
        description="Đường dẫn local nơi repo được clone về (nếu đã hoàn thành)",
    )
    error_log: str | None = Field(
        default=None, description="Lưu log lỗi nếu có trong quá trình ingestion"
    )
    fingerprint: dict | None = Field(
        default=None,
        sa_column=Column(JSONB),
        description="Thông tin metadata về project (ngôn ngữ, framework, structure)",
    )
    total_files: int = Field(default=0, description="Tổng số file cần xử lý")
    processed_files: int = Field(default=0, description="Số file đã xử lý xong")
    progress: float = Field(default=0.0, description="Tiến độ xử lý (%)")
    last_commit_hash: str | None = Field(
        default=None, description="Hash commit cuối cùng đã index thành công"
    )
    created_at: datetime = Field(
        default_factory=get_now, description="Thời điểm tạo record"
    )
    updated_at: datetime = Field(
        default_factory=get_now, description="Thời điểm cập nhật gần nhất"
    )


class IngestionJob(BaseModel, table=True):
    __tablename__ = "ingestion_jobs"

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, index=True, max_length=32
    )
    repo_id: str = Field(
        foreign_key="repos.id", index=True, description="ID của repo liên quan"
    )
    job_type: str = Field(description="Loại job: clone | index")
    status: str = Field(
        default=JobStatus.pending,
        description="Trạng thái job: pending | in_progress | completed | failed",
        index=True,
    )
    started_at: datetime | None = Field(
        default=None, description="Thời điểm bắt đầu job"
    )
    completed_at: datetime | None = Field(
        default=None, description="Thời điểm hoàn thành job"
    )
    error_log: str | None = Field(
        default=None, description="Lưu log lỗi nếu có trong quá trình thực thi"
    )
    created_at: datetime = Field(
        default_factory=get_now, description="Thời điểm tạo record"
    )
    updated_at: datetime = Field(
        default_factory=get_now, description="Thời điểm cập nhật gần nhất"
    )


class GithubRepo(BaseModel, table=True):
    __tablename__ = "github_repos"
    __table_args__ = (
        UniqueConstraint(
            "user_github_id", "github_repo_id", name="uq_user_github_repo"
        ),
    )

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, index=True, max_length=32
    )
    user_github_id: str = Field(
        foreign_key="user_github.id", index=True, description="ID của user github"
    )
    github_repo_id: int = Field(description="GitHub repo ID")
    name: str = Field(max_length=256, description="Tên repo")
    full_name: str = Field(
        max_length=256, index=True, description="Full name (owner/repo)"
    )
    description: str | None = Field(default=None, description="Mô tả repo")
    html_url: str = Field(max_length=512, description="GitHub URL")
    clone_url: str = Field(max_length=512, description="Clone URL")
    default_branch: str = Field(default="main", max_length=64)
    private: bool = Field(default=False, description="Is private repo")
    language: str | None = Field(
        default=None, max_length=64, description="Primary language"
    )
    stargazers_count: int = Field(default=0, description="Stars count")
    created_at: datetime = Field(
        default_factory=get_now, description="Thời điểm tạo record"
    )
    updated_at: datetime = Field(
        default_factory=get_now, description="Thời điểm cập nhật gần nhất"
    )


class LLMUsageLog(BaseModel, table=True):
    __tablename__ = "llm_usage_logs"

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, description="ID", max_length=32
    )
    purpose: str = Field(
        max_length=32, index=True,
        description="Mục đích: metadata | wiki | chat | verification | embedding | classify | overview"
    )
    model: str = Field(max_length=64, description="Tên model LLM đã sử dụng")
    provider: str = Field(default="openai", max_length=32, description="Nhà cung cấp LLM")
    prompt_tokens: int = Field(default=0, description="Số token prompt")
    completion_tokens: int = Field(default=0, description="Số token completion")
    total_tokens: int = Field(default=0, description="Tổng số token")
    estimated_cost: float = Field(default=0.0, description="Chi phí ước tính (USD)")
    user_id: str | None = Field(default=None, max_length=32, index=True, description="ID người dùng (nếu có)")
    repo_id: str | None = Field(default=None, max_length=32, index=True, description="ID repo (nếu có)")
    created_at: datetime = Field(
        default_factory=get_now, description="Thời điểm ghi nhận"
    )


class SystemEvent(BaseModel, table=True):
    __tablename__ = "system_events"

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, description="ID", max_length=32
    )
    event_type: str = Field(
        max_length=64, index=True,
        description="Loại sự kiện: ingestion_failure | llm_error | rate_limit | queue_backlog | indexing_failure"
    )
    severity: str = Field(
        max_length=16, description="Mức độ: warning | danger"
    )
    message: str = Field(description="Mô tả chi tiết sự kiện")
    details: dict | None = Field(
        default=None, sa_column=Column(JSONB), description="Thông tin bổ sung"
    )
    created_at: datetime = Field(
        default_factory=get_now, description="Thời điểm xảy ra sự kiện"
    )
    resolved_at: datetime | None = Field(
        default=None, description="Thời điểm xử lý"
    )
    resolved_by: str | None = Field(
        default=None, max_length=32, description="ID admin đã xử lý"
    )
