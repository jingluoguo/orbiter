from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.db.models import PromptTemplate
from app.schemas.llm import (
    PromptTemplateCreateRequest,
    PromptTemplateItem,
    PromptTemplateUpdateRequest,
)
from app.services.package_config import package_config_service


class PromptTemplateService:
    async def create_prompt(
        self, session: AsyncSession, payload: PromptTemplateCreateRequest
    ) -> PromptTemplateItem:
        await package_config_service.get_enabled_llm_config(session, payload.package_name)
        exists_stmt = select(PromptTemplate).where(
            PromptTemplate.package_name == payload.package_name,
            PromptTemplate.prompt_key == payload.prompt_key,
        )
        exists = (await session.execute(exists_stmt)).scalar_one_or_none()
        if exists:
            raise AppError("prompt key already exists", code=409, status_code=409)

        item = PromptTemplate(**payload.model_dump())
        session.add(item)
        await session.commit()
        await session.refresh(item)
        return PromptTemplateItem.model_validate(item)

    async def update_prompt(
        self, session: AsyncSession, payload: PromptTemplateUpdateRequest
    ) -> PromptTemplateItem:
        item = await session.get(PromptTemplate, payload.id)
        if not item:
            raise AppError("prompt template not found", code=404, status_code=404)
        for field, value in payload.model_dump(exclude_unset=True).items():
            if field != "id":
                setattr(item, field, value)
        await session.commit()
        await session.refresh(item)
        return PromptTemplateItem.model_validate(item)

    async def list_prompts(
        self,
        session: AsyncSession,
        package_name: str | None = None,
        prompt_key: str | None = None,
        is_enable: bool | None = None,
    ) -> list[PromptTemplateItem]:
        stmt: Select[tuple[PromptTemplate]] = select(PromptTemplate).order_by(PromptTemplate.id.desc())
        if package_name:
            stmt = stmt.where(PromptTemplate.package_name == package_name)
        if prompt_key:
            stmt = stmt.where(PromptTemplate.prompt_key == prompt_key)
        if is_enable is not None:
            stmt = stmt.where(PromptTemplate.is_enable == is_enable)
        result = await session.execute(stmt)
        return [PromptTemplateItem.model_validate(item) for item in result.scalars().all()]

    async def get_active_prompt(
        self, session: AsyncSession, package_name: str, prompt_key: str
    ) -> PromptTemplate:
        stmt = select(PromptTemplate).where(
            PromptTemplate.package_name == package_name,
            PromptTemplate.prompt_key == prompt_key,
            PromptTemplate.is_enable.is_(True),
        )
        item = (await session.execute(stmt)).scalar_one_or_none()
        if not item:
            raise AppError("prompt template not found", code=404, status_code=404)
        return item


prompt_template_service = PromptTemplateService()
