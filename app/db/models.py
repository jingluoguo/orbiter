from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PlatformType(StrEnum):
    android = "android"
    ios = "ios"
    harmony = "harmony"


class PushType(StrEnum):
    instant = "instant"
    schedule = "schedule"


class PushStatus(StrEnum):
    pending = "pending"
    success = "success"
    failed = "failed"
    cancelled = "cancelled"


class LlmCallStatus(StrEnum):
    success = "success"
    blocked = "blocked"
    failed = "failed"


class SafetyAction(StrEnum):
    block = "block"
    warn = "warn"


class AppPackageConfig(Base):
    __tablename__ = "app_package_config"
    __table_args__ = (UniqueConstraint("package_name", "platform", name="uq_package_platform"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    package_name: Mapped[str] = mapped_column(String(128), nullable=False)
    app_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    fcm_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    fcm_project_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    fcm_service_account_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    apns_key_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    apns_team_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    apns_cert_path: Mapped[str | None] = mapped_column(String(256), nullable=True)
    apns_bundle_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    apns_auth_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    apns_use_sandbox: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    harmony_app_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    harmony_client_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    harmony_client_secret: Mapped[str | None] = mapped_column(Text, nullable=True)
    harmony_token_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    harmony_push_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    is_enable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    llm_enable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    update_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PushRecord(Base):
    __tablename__ = "push_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    package_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    app_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    device_type: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    device_token: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    extra: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    push_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    schedule_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    execute_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    fail_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_reach: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class LlmApiKey(Base):
    __tablename__ = "llm_api_key"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    package_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    key_name: Mapped[str] = mapped_column(String(64), nullable=False)
    account_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    device_uuid: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    client_system: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    api_key_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    expire_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_enable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_used_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    create_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    update_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PromptTemplate(Base):
    __tablename__ = "prompt_template"
    __table_args__ = (UniqueConstraint("package_name", "prompt_key", name="uq_prompt_package_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    package_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    prompt_key: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_name: Mapped[str] = mapped_column(String(64), nullable=False)
    scene: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_prompt_template: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_enable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    update_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class SafetyRule(Base):
    __tablename__ = "safety_rule"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_name: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    pattern: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False, default=SafetyAction.block.value)
    is_enable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    create_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    update_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class LlmRecord(Base):
    __tablename__ = "llm_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trace_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    package_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    api_key_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    prompt_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    prompt_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    request_messages: Mapped[list | None] = mapped_column(JSON, nullable=True)
    request_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    user_input: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    safety_result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    fail_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    create_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
