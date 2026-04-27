"""switch llm api key to plain identity

Revision ID: 20260428_0005
Revises: 20260428_0004
Create Date: 2026-04-28 00:00:05
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260428_0005"
down_revision = "20260428_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("llm_api_key", sa.Column("api_key", sa.String(length=512), nullable=True))
    op.execute("UPDATE llm_api_key SET api_key = package_name || ':' || account_id || ':' || device_uuid")
    op.alter_column("llm_api_key", "api_key", nullable=False)
    op.create_unique_constraint("uq_llm_api_key_identity", "llm_api_key", ["package_name", "account_id", "device_uuid"])
    op.create_unique_constraint("uq_llm_api_key_value", "llm_api_key", ["api_key"])
    op.drop_column("llm_api_key", "api_key_hash")


def downgrade() -> None:
    op.add_column("llm_api_key", sa.Column("api_key_hash", sa.String(length=128), nullable=True))
    op.execute("UPDATE llm_api_key SET api_key_hash = api_key")
    op.alter_column("llm_api_key", "api_key_hash", nullable=False)
    op.drop_constraint("uq_llm_api_key_value", "llm_api_key", type_="unique")
    op.drop_constraint("uq_llm_api_key_identity", "llm_api_key", type_="unique")
    op.drop_column("llm_api_key", "api_key")
