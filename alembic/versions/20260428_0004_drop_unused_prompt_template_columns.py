"""drop unused prompt template columns

Revision ID: 20260428_0004
Revises: 20260427_0003
Create Date: 2026-04-28 00:00:04
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260428_0004"
down_revision = "20260427_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("prompt_template", "system_prompt")
    op.drop_column("prompt_template", "model_type")
    op.drop_column("prompt_template", "model_name")
    op.drop_column("prompt_template", "scene")


def downgrade() -> None:
    op.add_column("prompt_template", sa.Column("scene", sa.String(length=64), nullable=True))
    op.add_column("prompt_template", sa.Column("model_name", sa.String(length=64), nullable=True))
    op.add_column("prompt_template", sa.Column("model_type", sa.String(length=32), nullable=True))
    op.add_column("prompt_template", sa.Column("system_prompt", sa.Text(), nullable=True))
