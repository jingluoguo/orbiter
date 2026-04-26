"""add llm module

Revision ID: 20260427_0002
Revises: 20260425_0001
Create Date: 2026-04-27 00:00:02
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260427_0002"
down_revision = "20260425_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "app_package_config",
        sa.Column("llm_enable", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )

    op.create_table(
        "llm_api_key",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("package_name", sa.String(length=128), nullable=False),
        sa.Column("key_name", sa.String(length=64), nullable=False),
        sa.Column("api_key_hash", sa.String(length=128), nullable=False),
        sa.Column("expire_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_enable", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_used_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("create_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("update_time", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("api_key_hash"),
    )
    op.create_index("ix_llm_api_key_package_name", "llm_api_key", ["package_name"], unique=False)

    op.create_table(
        "prompt_template",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("package_name", sa.String(length=128), nullable=False),
        sa.Column("prompt_key", sa.String(length=64), nullable=False),
        sa.Column("prompt_name", sa.String(length=64), nullable=False),
        sa.Column("scene", sa.String(length=64), nullable=True),
        sa.Column("model_name", sa.String(length=64), nullable=True),
        sa.Column("model_type", sa.String(length=32), nullable=True),
        sa.Column("system_prompt", sa.Text(), nullable=True),
        sa.Column("user_prompt_template", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_enable", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("create_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("update_time", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("package_name", "prompt_key", name="uq_prompt_package_key"),
    )
    op.create_index("ix_prompt_template_package_name", "prompt_template", ["package_name"], unique=False)

    op.create_table(
        "safety_rule",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("rule_name", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("pattern", sa.Text(), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("is_enable", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("create_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("update_time", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_safety_rule_category", "safety_rule", ["category"], unique=False)

    op.create_table(
        "llm_record",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("trace_id", sa.String(length=64), nullable=False),
        sa.Column("package_name", sa.String(length=128), nullable=False),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("api_key_id", sa.Integer(), nullable=True),
        sa.Column("prompt_id", sa.Integer(), nullable=True),
        sa.Column("prompt_key", sa.String(length=64), nullable=True),
        sa.Column("model_name", sa.String(length=64), nullable=False),
        sa.Column("model_type", sa.String(length=32), nullable=False),
        sa.Column("request_messages", sa.JSON(), nullable=True),
        sa.Column("request_metadata", sa.JSON(), nullable=True),
        sa.Column("user_input", sa.Text(), nullable=False),
        sa.Column("prompt_text", sa.Text(), nullable=True),
        sa.Column("system_prompt", sa.Text(), nullable=True),
        sa.Column("output_text", sa.Text(), nullable=True),
        sa.Column("output_raw", sa.JSON(), nullable=True),
        sa.Column("safety_result", sa.JSON(), nullable=True),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_tokens", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("fail_reason", sa.Text(), nullable=True),
        sa.Column("create_time", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trace_id"),
    )
    op.create_index("ix_llm_record_api_key_id", "llm_record", ["api_key_id"], unique=False)
    op.create_index("ix_llm_record_create_time", "llm_record", ["create_time"], unique=False)
    op.create_index("ix_llm_record_model_name", "llm_record", ["model_name"], unique=False)
    op.create_index("ix_llm_record_model_type", "llm_record", ["model_type"], unique=False)
    op.create_index("ix_llm_record_package_name", "llm_record", ["package_name"], unique=False)
    op.create_index("ix_llm_record_prompt_id", "llm_record", ["prompt_id"], unique=False)
    op.create_index("ix_llm_record_status", "llm_record", ["status"], unique=False)
    op.create_index("ix_llm_record_total_tokens", "llm_record", ["total_tokens"], unique=False)
    op.create_index("ix_llm_record_user_id", "llm_record", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_llm_record_user_id", table_name="llm_record")
    op.drop_index("ix_llm_record_total_tokens", table_name="llm_record")
    op.drop_index("ix_llm_record_status", table_name="llm_record")
    op.drop_index("ix_llm_record_prompt_id", table_name="llm_record")
    op.drop_index("ix_llm_record_package_name", table_name="llm_record")
    op.drop_index("ix_llm_record_model_type", table_name="llm_record")
    op.drop_index("ix_llm_record_model_name", table_name="llm_record")
    op.drop_index("ix_llm_record_create_time", table_name="llm_record")
    op.drop_index("ix_llm_record_api_key_id", table_name="llm_record")
    op.drop_table("llm_record")

    op.drop_index("ix_safety_rule_category", table_name="safety_rule")
    op.drop_table("safety_rule")

    op.drop_index("ix_prompt_template_package_name", table_name="prompt_template")
    op.drop_table("prompt_template")

    op.drop_index("ix_llm_api_key_package_name", table_name="llm_api_key")
    op.drop_table("llm_api_key")

    op.drop_column("app_package_config", "llm_enable")
