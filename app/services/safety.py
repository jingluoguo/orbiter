from sqlalchemy import Select, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppError
from app.db.models import SafetyAction, SafetyRule
from app.schemas.llm import (
    SafetyRuleCreateRequest,
    SafetyRuleItem,
    SafetyRuleUpdateRequest,
)


class SafetyService:
    async def create_rule(self, session: AsyncSession, payload: SafetyRuleCreateRequest) -> SafetyRuleItem:
        item = SafetyRule(**payload.model_dump())
        session.add(item)
        await session.commit()
        await session.refresh(item)
        return SafetyRuleItem.model_validate(item)

    async def update_rule(self, session: AsyncSession, payload: SafetyRuleUpdateRequest) -> SafetyRuleItem:
        item = await session.get(SafetyRule, payload.id)
        if not item:
            raise AppError("safety rule not found", code=404, status_code=404)
        for field, value in payload.model_dump(exclude_unset=True).items():
            if field != "id":
                setattr(item, field, value)
        await session.commit()
        await session.refresh(item)
        return SafetyRuleItem.model_validate(item)

    async def delete_rule(self, session: AsyncSession, item_id: int) -> None:
        item = await session.get(SafetyRule, item_id)
        if not item:
            raise AppError("safety rule not found", code=404, status_code=404)
        await session.execute(delete(SafetyRule).where(SafetyRule.id == item_id))
        await session.commit()

    async def list_rules(
        self,
        session: AsyncSession,
        category: str | None = None,
        is_enable: bool | None = None,
    ) -> list[SafetyRuleItem]:
        stmt: Select[tuple[SafetyRule]] = select(SafetyRule).order_by(SafetyRule.id.desc())
        if category:
            stmt = stmt.where(SafetyRule.category == category)
        if is_enable is not None:
            stmt = stmt.where(SafetyRule.is_enable == is_enable)
        result = await session.execute(stmt)
        return [SafetyRuleItem.model_validate(item) for item in result.scalars().all()]

    async def scan_texts(self, session: AsyncSession, texts: list[str]) -> dict:
        if not settings.content_safety_enable:
            return {"enabled": False, "blocked": False, "hits": []}

        stmt = select(SafetyRule).where(SafetyRule.is_enable.is_(True))
        rules = (await session.execute(stmt)).scalars().all()
        normalized_texts = [text.lower() for text in texts if text]
        hits: list[dict] = []
        blocked = False
        for rule in rules:
            needle = rule.pattern.lower()
            if any(needle in text for text in normalized_texts):
                hit = {
                    "rule_id": rule.id,
                    "rule_name": rule.rule_name,
                    "category": rule.category,
                    "action": rule.action,
                    "pattern": rule.pattern,
                }
                hits.append(hit)
                if rule.action == SafetyAction.block.value:
                    blocked = True
        return {"enabled": True, "blocked": blocked, "hits": hits}


safety_service = SafetyService()
