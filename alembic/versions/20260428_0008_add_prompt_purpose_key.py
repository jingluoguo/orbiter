"""add prompt description

Revision ID: 20260428_0008
Revises: 20260428_0007
Create Date: 2026-04-28 00:00:08
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260428_0008"
down_revision = "20260428_0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "prompt_template",
        sa.Column("prompt_desc", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("prompt_template", "prompt_desc")
