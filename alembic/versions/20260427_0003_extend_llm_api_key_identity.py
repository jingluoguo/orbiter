"""extend llm api key identity

Revision ID: 20260427_0003
Revises: 20260427_0002
Create Date: 2026-04-27 00:00:03
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260427_0003"
down_revision = "20260427_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "llm_api_key",
        sa.Column("account_id", sa.String(length=128), nullable=False, server_default=sa.text("'unknown'")),
    )
    op.add_column(
        "llm_api_key",
        sa.Column("device_uuid", sa.String(length=128), nullable=False, server_default=sa.text("'unknown'")),
    )
    op.add_column(
        "llm_api_key",
        sa.Column("client_system", sa.String(length=32), nullable=False, server_default=sa.text("'unknown'")),
    )
    op.create_index("ix_llm_api_key_account_id", "llm_api_key", ["account_id"], unique=False)
    op.create_index("ix_llm_api_key_device_uuid", "llm_api_key", ["device_uuid"], unique=False)
    op.create_index("ix_llm_api_key_client_system", "llm_api_key", ["client_system"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_llm_api_key_client_system", table_name="llm_api_key")
    op.drop_index("ix_llm_api_key_device_uuid", table_name="llm_api_key")
    op.drop_index("ix_llm_api_key_account_id", table_name="llm_api_key")
    op.drop_column("llm_api_key", "client_system")
    op.drop_column("llm_api_key", "device_uuid")
    op.drop_column("llm_api_key", "account_id")
