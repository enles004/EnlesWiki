from datetime import datetime

from sqlalchemy import Column, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from libs.common import generate_uuid
from libs.datetime import get_now
from src.domain.sql_models import BaseModel


class AuditLog(BaseModel, table=True):
    __tablename__ = "audit_logs"

    id: str = Field(default_factory=generate_uuid, primary_key=True, max_length=32)
    admin_id: str = Field(max_length=32, index=True)
    action: str = Field(max_length=64, index=True)
    target_type: str = Field(max_length=32)
    target_id: str | None = Field(default=None, max_length=32)
    details: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    created_at: datetime = Field(
        default_factory=get_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
