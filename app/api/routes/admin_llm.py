from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.schemas.common import ApiResponse
from app.schemas.llm import (
    LlmApiKeyCreateRequest,
    LlmApiKeyCreateResponse,
    LlmApiKeyItem,
    LlmApiKeyRevokeRequest,
    PromptTemplateCreateRequest,
    PromptTemplateItem,
    PromptTemplateUpdateRequest,
    SafetyRuleCreateRequest,
    SafetyRuleDeleteRequest,
    SafetyRuleItem,
    SafetyRuleUpdateRequest,
)
from app.services.llm_api_key import llm_api_key_service
from app.services.prompt_template import prompt_template_service
from app.services.safety import safety_service


router = APIRouter(prefix="/admin/llm")


@router.post("/api-key/create", response_model=ApiResponse[LlmApiKeyCreateResponse])
async def create_api_key(
    payload: LlmApiKeyCreateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[LlmApiKeyCreateResponse]:
    """为指定应用创建临时 LLM 访问密钥，并记录账号、设备 UUID 和客户端系统。"""
    result = await llm_api_key_service.create_key(
        session,
        package_name=payload.package_name,
        key_name=payload.key_name,
        account_id=payload.account_id,
        device_uuid=payload.device_uuid,
        client_system=payload.client_system,
        expire_days=payload.expire_days,
    )
    return ApiResponse.success(data=result, msg="llm api key created")


@router.get("/api-key/list", response_model=ApiResponse[list[LlmApiKeyItem]])
async def list_api_keys(
    package_name: str | None = Query(default=None),
    account_id: str | None = Query(default=None),
    device_uuid: str | None = Query(default=None),
    client_system: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[LlmApiKeyItem]]:
    """查询临时 LLM 密钥列表，可按应用、账号、设备 UUID 和客户端系统筛选。"""
    items = await llm_api_key_service.list_keys(
        session,
        package_name=package_name,
        account_id=account_id,
        device_uuid=device_uuid,
        client_system=client_system,
    )
    return ApiResponse.success(data=items)


@router.post("/api-key/revoke", response_model=ApiResponse[LlmApiKeyItem])
async def revoke_api_key(
    payload: LlmApiKeyRevokeRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[LlmApiKeyItem]:
    """吊销指定的临时 LLM 密钥。"""
    item = await llm_api_key_service.revoke_key(session, payload.id)
    return ApiResponse.success(data=item, msg="llm api key revoked")


@router.post("/prompt/create", response_model=ApiResponse[PromptTemplateItem])
async def create_prompt(
    payload: PromptTemplateCreateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[PromptTemplateItem]:
    """创建提示词模板。"""
    item = await prompt_template_service.create_prompt(session, payload)
    return ApiResponse.success(data=item, msg="prompt template created")


@router.post("/prompt/update", response_model=ApiResponse[PromptTemplateItem])
async def update_prompt(
    payload: PromptTemplateUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[PromptTemplateItem]:
    """更新提示词模板。"""
    item = await prompt_template_service.update_prompt(session, payload)
    return ApiResponse.success(data=item, msg="prompt template updated")


@router.get("/prompt/list", response_model=ApiResponse[list[PromptTemplateItem]])
async def list_prompts(
    package_name: str | None = Query(default=None),
    prompt_key: str | None = Query(default=None),
    is_enable: bool | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[PromptTemplateItem]]:
    """查询提示词模板列表。"""
    items = await prompt_template_service.list_prompts(
        session,
        package_name=package_name,
        prompt_key=prompt_key,
        is_enable=is_enable,
    )
    return ApiResponse.success(data=items)


@router.post("/safety-rule/create", response_model=ApiResponse[SafetyRuleItem])
async def create_safety_rule(
    payload: SafetyRuleCreateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[SafetyRuleItem]:
    """创建内容安全规则，用于敏感词和违法内容拦截。"""
    item = await safety_service.create_rule(session, payload)
    return ApiResponse.success(data=item, msg="safety rule created")


@router.post("/safety-rule/update", response_model=ApiResponse[SafetyRuleItem])
async def update_safety_rule(
    payload: SafetyRuleUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[SafetyRuleItem]:
    """更新内容安全规则。"""
    item = await safety_service.update_rule(session, payload)
    return ApiResponse.success(data=item, msg="safety rule updated")


@router.post("/safety-rule/delete", response_model=ApiResponse[dict])
async def delete_safety_rule(
    payload: SafetyRuleDeleteRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[dict]:
    """删除内容安全规则。"""
    await safety_service.delete_rule(session, payload.id)
    return ApiResponse.success(data={"id": payload.id}, msg="safety rule deleted")


@router.get("/safety-rule/list", response_model=ApiResponse[list[SafetyRuleItem]])
async def list_safety_rules(
    category: str | None = Query(default=None),
    is_enable: bool | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[SafetyRuleItem]]:
    """查询内容安全规则列表。"""
    items = await safety_service.list_rules(session, category=category, is_enable=is_enable)
    return ApiResponse.success(data=items)
