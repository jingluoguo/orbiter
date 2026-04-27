from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class LlmGenerateRequest(BaseModel):
    prompt_key: str | None = Field(default=None, max_length=64, description="提示词模板标识，不传则走默认模型直出")
    input_text: str = Field(..., min_length=1)


class LlmGenerateResponse(BaseModel):
    trace_id: str
    package_name: str
    user_id: str
    model_name: str
    model_type: str
    output_text: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    status: str
    blocked: bool = False


class LlmRecordItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trace_id: str
    package_name: str
    user_id: str
    prompt_key: str | None = None
    model_name: str
    model_type: str
    total_tokens: int
    status: str
    create_time: datetime


class LlmRecordDetail(LlmRecordItem):
    request_messages: list[dict[str, Any]] | None = None
    request_metadata: dict[str, Any] | None = None
    user_input: str
    prompt_text: str | None = None
    system_prompt: str | None = None
    output_text: str | None = None
    output_raw: dict[str, Any] | None = None
    safety_result: dict[str, Any] | None = None
    prompt_tokens: int
    completion_tokens: int
    fail_reason: str | None = None


class LlmStatsOverview(BaseModel):
    total_calls: int
    success_calls: int
    blocked_calls: int
    failed_calls: int
    total_tokens: int
    prompt_tokens: int
    completion_tokens: int


class LlmUsageGroupItem(BaseModel):
    dimension: str
    call_count: int
    total_tokens: int


class LlmUsageTrendItem(BaseModel):
    bucket: datetime
    call_count: int
    total_tokens: int


class LlmApiKeyCreateRequest(BaseModel):
    package_name: str = Field(..., max_length=128)
    key_name: str = Field(..., max_length=64)
    account_id: str = Field(..., max_length=128)
    device_uuid: str = Field(..., max_length=128)
    client_system: str = Field(..., max_length=32, description="例如 android、ios、google_play、harmony")


class LlmApiKeyRevokeRequest(BaseModel):
    id: int


class LlmApiKeyItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    package_name: str
    key_name: str
    account_id: str
    device_uuid: str
    client_system: str
    api_key: str
    is_enable: bool
    last_used_time: datetime | None = None
    create_time: datetime
    update_time: datetime


class LlmApiKeyCreateResponse(BaseModel):
    item: LlmApiKeyItem
    api_key: str


class PromptTemplateCreateRequest(BaseModel):
    package_name: str = Field(..., max_length=128)
    prompt_name: str = Field(..., max_length=64)
    prompt_desc: str | None = Field(default=None, max_length=255, description="提示词描述或副标题")
    prompt_content: str = Field(..., min_length=1)
    is_enable: bool = True


class PromptTemplateUpdateRequest(BaseModel):
    id: int
    prompt_name: str | None = Field(default=None, max_length=64)
    prompt_desc: str | None = Field(default=None, max_length=255)
    user_prompt_template: str | None = None
    version: int | None = Field(default=None, ge=1)
    is_enable: bool | None = None


class PromptTemplateItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    package_name: str
    prompt_key: str
    prompt_name: str
    prompt_desc: str | None = None
    user_prompt_template: str
    version: int
    is_enable: bool
    create_time: datetime
    update_time: datetime


class SafetyRuleCreateRequest(BaseModel):
    rule_name: str = Field(..., max_length=64)
    category: str = Field(..., max_length=32)
    pattern: str = Field(..., min_length=1)
    action: str = Field(default="block", max_length=16)
    is_enable: bool = True


class SafetyRuleUpdateRequest(BaseModel):
    id: int
    rule_name: str | None = Field(default=None, max_length=64)
    category: str | None = Field(default=None, max_length=32)
    pattern: str | None = None
    action: str | None = Field(default=None, max_length=16)
    is_enable: bool | None = None


class SafetyRuleDeleteRequest(BaseModel):
    id: int


class SafetyRuleItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_name: str
    category: str
    pattern: str
    action: str
    is_enable: bool
    create_time: datetime
    update_time: datetime
