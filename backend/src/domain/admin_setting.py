from datetime import datetime

from sqlalchemy import Column, DateTime
from sqlmodel import Field

from libs.datetime import get_now
from src.domain.sql_models import BaseModel


class AdminSetting(BaseModel, table=True):
    __tablename__ = "admin_settings"

    key: str = Field(primary_key=True, max_length=128)
    value: str = Field(max_length=4096)
    updated_at: datetime = Field(
        default_factory=get_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_by: str = Field(max_length=32)
