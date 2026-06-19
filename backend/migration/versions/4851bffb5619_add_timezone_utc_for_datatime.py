"""add timezone utc for datatime

Revision ID: 4851bffb5619
Revises: bb2516262c34
Create Date: 2026-01-05 16:42:11.677997

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4851bffb5619"
down_revision: Union[str, Sequence[str], None] = "bb2516262c34"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Cập nhật bảng users
    op.alter_column("users", "created_at", type_=sa.DateTime(timezone=True))
    op.alter_column("users", "updated_at", type_=sa.DateTime(timezone=True))

    # Cập nhật bảng user_github
    op.alter_column("user_github", "created_at", type_=sa.DateTime(timezone=True))
    op.alter_column("user_github", "updated_at", type_=sa.DateTime(timezone=True))

    # Cập nhật bảng repos
    op.alter_column("repos", "created_at", type_=sa.DateTime(timezone=True))
    op.alter_column("repos", "updated_at", type_=sa.DateTime(timezone=True))

    # Cập nhật bảng ingestion_jobs
    op.alter_column("ingestion_jobs", "started_at", type_=sa.DateTime(timezone=True))
    op.alter_column("ingestion_jobs", "completed_at", type_=sa.DateTime(timezone=True))
    op.alter_column("ingestion_jobs", "created_at", type_=sa.DateTime(timezone=True))
    op.alter_column("ingestion_jobs", "updated_at", type_=sa.DateTime(timezone=True))


def downgrade() -> None:
    # Trả về TIMESTAMP WITHOUT TIME ZONE nếu cần
    op.alter_column("users", "created_at", type_=sa.DateTime(timezone=False))
    op.alter_column("users", "updated_at", type_=sa.DateTime(timezone=False))

    op.alter_column("user_github", "created_at", type_=sa.DateTime(timezone=False))
    op.alter_column("user_github", "updated_at", type_=sa.DateTime(timezone=False))

    op.alter_column("repos", "created_at", type_=sa.DateTime(timezone=False))
    op.alter_column("repos", "updated_at", type_=sa.DateTime(timezone=False))

    op.alter_column("ingestion_jobs", "started_at", type_=sa.DateTime(timezone=False))
    op.alter_column("ingestion_jobs", "completed_at", type_=sa.DateTime(timezone=False))
    op.alter_column("ingestion_jobs", "created_at", type_=sa.DateTime(timezone=False))
    op.alter_column("ingestion_jobs", "updated_at", type_=sa.DateTime(timezone=False))
