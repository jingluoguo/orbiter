"""init push schema

Revision ID: 20260425_0001
Revises:
Create Date: 2026-04-25 00:00:01
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260425_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "app_package_config",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("package_name", sa.String(length=128), nullable=False),
        sa.Column("app_name", sa.String(length=64), nullable=True),
        sa.Column("platform", sa.String(length=16), nullable=False),
        sa.Column("fcm_key", sa.Text(), nullable=True),
        sa.Column("fcm_project_id", sa.String(length=128), nullable=True),
        sa.Column("fcm_service_account_json", sa.Text(), nullable=True),
        sa.Column("apns_key_id", sa.String(length=32), nullable=True),
        sa.Column("apns_team_id", sa.String(length=32), nullable=True),
        sa.Column("apns_cert_path", sa.String(length=256), nullable=True),
        sa.Column("apns_bundle_id", sa.String(length=128), nullable=True),
        sa.Column("apns_auth_key", sa.Text(), nullable=True),
        sa.Column("apns_use_sandbox", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("harmony_app_id", sa.String(length=64), nullable=True),
        sa.Column("harmony_client_id", sa.String(length=64), nullable=True),
        sa.Column("harmony_client_secret", sa.Text(), nullable=True),
        sa.Column("harmony_token_url", sa.String(length=256), nullable=True),
        sa.Column("harmony_push_url", sa.String(length=256), nullable=True),
        sa.Column("is_enable", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("create_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("update_time", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("package_name", "platform", name="uq_package_platform"),
    )
    op.create_table(
        "push_record",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("task_id", sa.String(length=64), nullable=False),
        sa.Column("package_name", sa.String(length=128), nullable=False),
        sa.Column("app_name", sa.String(length=64), nullable=True),
        sa.Column("device_type", sa.String(length=16), nullable=True),
        sa.Column("device_token", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("extra", sa.JSON(), nullable=True),
        sa.Column("push_type", sa.String(length=16), nullable=True),
        sa.Column("schedule_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("execute_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("fail_reason", sa.Text(), nullable=True),
        sa.Column("is_reach", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("create_time", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_id"),
    )
    op.create_index("ix_push_record_package_name", "push_record", ["package_name"], unique=False)
    op.create_index("ix_push_record_device_type", "push_record", ["device_type"], unique=False)
    op.create_index("ix_push_record_status", "push_record", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_push_record_status", table_name="push_record")
    op.drop_index("ix_push_record_device_type", table_name="push_record")
    op.drop_index("ix_push_record_package_name", table_name="push_record")
    op.drop_table("push_record")
    op.drop_table("app_package_config")
