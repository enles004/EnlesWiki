from datetime import datetime

from sqlmodel import Field

from libs.common import generate_uuid
from libs.datetime import get_now
from src.domain.sql_models import BaseModel


class Notification(BaseModel, table=True):
    __tablename__ = "notifications"

    id: str = Field(
        default_factory=generate_uuid, primary_key=True, max_length=32,
        description="Notification ID",
    )
    user_id: str | None = Field(
        default=None, max_length=32, index=True,
        description="Target user (NULL = broadcast to all users)",
    )
    title: str = Field(
        max_length=255,
        description="Notification title",
    )
    body: str = Field(
        default="", max_length=1024,
        description="Notification body content",
    )
    type: str = Field(
        default="system", max_length=32,
        description="Notification type: system | admin | indexing | error",
    )
    is_read: bool = Field(
        default=False,
        description="Whether the notification has been read",
    )
    created_at: datetime = Field(
        default_factory=get_now,
        description="When the notification was created",
    )
