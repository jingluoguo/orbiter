"""drop llm api key expire time

Revision ID: 20260428_0006
Revises: 20260428_0005
Create Date: 2026-04-28 00:00:06
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260428_0006"
down_revision = "20260428_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("llm_api_key", "expire_time")


def downgrade() -> None:
    op.add_column("llm_api_key", sa.Column("expire_time", sa.DateTime(timezone=True), nullable=True))
