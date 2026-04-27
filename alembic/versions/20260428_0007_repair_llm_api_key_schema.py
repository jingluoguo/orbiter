"""repair llm api key schema

Revision ID: 20260428_0007
Revises: 20260428_0006
Create Date: 2026-04-28 00:00:07
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260428_0007"
down_revision = "20260428_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("llm_api_key")}
    unique_constraints = {item["name"] for item in inspector.get_unique_constraints("llm_api_key")}

    if "api_key" not in columns:
        op.add_column("llm_api_key", sa.Column("api_key", sa.String(length=512), nullable=True))
        columns.add("api_key")

    if {"package_name", "account_id", "device_uuid"}.issubset(columns):
        op.execute("UPDATE llm_api_key SET api_key = package_name || ':' || account_id || ':' || device_uuid WHERE api_key IS NULL")
        op.alter_column("llm_api_key", "api_key", nullable=False)

    if "uq_llm_api_key_identity" not in unique_constraints:
        op.create_unique_constraint(
            "uq_llm_api_key_identity",
            "llm_api_key",
            ["package_name", "account_id", "device_uuid"],
        )

    if "uq_llm_api_key_value" not in unique_constraints:
        op.create_unique_constraint("uq_llm_api_key_value", "llm_api_key", ["api_key"])

    if "api_key_hash" in columns:
        op.drop_column("llm_api_key", "api_key_hash")

    if "expire_time" in columns:
        op.drop_column("llm_api_key", "expire_time")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("llm_api_key")}
    unique_constraints = {item["name"] for item in inspector.get_unique_constraints("llm_api_key")}

    if "expire_time" not in columns:
        op.add_column("llm_api_key", sa.Column("expire_time", sa.DateTime(timezone=True), nullable=True))

    if "api_key_hash" not in columns:
        op.add_column("llm_api_key", sa.Column("api_key_hash", sa.String(length=128), nullable=True))
        op.execute("UPDATE llm_api_key SET api_key_hash = api_key WHERE api_key_hash IS NULL")
        op.alter_column("llm_api_key", "api_key_hash", nullable=False)

    if "uq_llm_api_key_value" in unique_constraints:
        op.drop_constraint("uq_llm_api_key_value", "llm_api_key", type_="unique")

    if "uq_llm_api_key_identity" in unique_constraints:
        op.drop_constraint("uq_llm_api_key_identity", "llm_api_key", type_="unique")

    if "api_key" in columns:
        op.drop_column("llm_api_key", "api_key")
