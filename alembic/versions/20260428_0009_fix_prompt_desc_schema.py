"""fix prompt desc schema

Revision ID: 20260428_0009
Revises: 20260428_0008
Create Date: 2026-04-28 00:00:09
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260428_0009"
down_revision = "20260428_0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("prompt_template")}
    indexes = {item["name"] for item in inspector.get_indexes("prompt_template")}
    unique_constraints = {item["name"] for item in inspector.get_unique_constraints("prompt_template")}

    if "purpose_key" in columns and "prompt_desc" not in columns:
        op.alter_column("prompt_template", "purpose_key", new_column_name="prompt_desc")
        columns.remove("purpose_key")
        columns.add("prompt_desc")

    if "prompt_desc" not in columns:
        op.add_column("prompt_template", sa.Column("prompt_desc", sa.String(length=255), nullable=True))

    if "ix_prompt_template_purpose_key" in indexes:
        op.drop_index("ix_prompt_template_purpose_key", table_name="prompt_template")

    if "uq_prompt_package_purpose_key" in unique_constraints:
        op.drop_constraint("uq_prompt_package_purpose_key", "prompt_template", type_="unique")

    llm_record_columns = {column["name"] for column in inspector.get_columns("llm_record")}
    if "purpose_key" in llm_record_columns:
        op.drop_column("llm_record", "purpose_key")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("prompt_template")}

    if "prompt_desc" in columns and "purpose_key" not in columns:
        op.alter_column("prompt_template", "prompt_desc", new_column_name="purpose_key")
        op.create_unique_constraint("uq_prompt_package_purpose_key", "prompt_template", ["package_name", "purpose_key"])
        op.create_index("ix_prompt_template_purpose_key", "prompt_template", ["purpose_key"], unique=False)

    llm_record_columns = {column["name"] for column in inspector.get_columns("llm_record")}
    if "purpose_key" not in llm_record_columns:
        op.add_column("llm_record", sa.Column("purpose_key", sa.String(length=64), nullable=True))
