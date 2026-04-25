from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.db.models import PlatformType, PushStatus, PushType


class PushSendRequest(BaseModel):
    package_name: str = Field(..., max_length=128)
    device_type: PlatformType
    token: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    extra: dict[str, Any] | None = None
    delay_seconds: int | None = Field(default=None, ge=1)
    schedule_time: datetime | None = None

    @model_validator(mode="after")
    def validate_schedule_mode(self) -> "PushSendRequest":
        if self.delay_seconds is not None and self.schedule_time is not None:
            raise ValueError("delay_seconds and schedule_time cannot be used together")
        if self.schedule_time is not None and self.schedule_time.tzinfo is None:
            self.schedule_time = self.schedule_time.replace(tzinfo=timezone.utc)
        return self


class PushSendResponse(BaseModel):
    task_id: str
    push_type: PushType
    status: PushStatus
    schedule_time: datetime | None = None


class PushTaskInfo(BaseModel):
    task_id: str
    package_name: str
    device_type: str | None = None
    status: str
    push_type: str | None = None
    schedule_time: datetime | None = None
    execute_time: datetime | None = None
    fail_reason: str | None = None


class PushCancelRequest(BaseModel):
    task_id: str
    package_name: str


class PushRecordItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: str
    package_name: str
    app_name: str | None = None
    device_type: str | None = None
    title: str | None = None
    push_type: str | None = None
    status: str
    is_reach: bool
    schedule_time: datetime | None = None
    execute_time: datetime | None = None
    create_time: datetime


class PushRecordDetail(PushRecordItem):
    device_token: str
    content: str | None = None
    extra: dict[str, Any] | None = None
    fail_reason: str | None = None


class PushOverview(BaseModel):
    total_count: int
    success_count: int
    failed_count: int
    cancelled_count: int
    pending_count: int
    success_rate: float
    reach_rate: float
