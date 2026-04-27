from datetime import datetime, timezone

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.db.models import LlmApiKey
from app.schemas.llm import LlmApiKeyCreateResponse, LlmApiKeyItem
from app.services.package_config import package_config_service


class LlmApiKeyService:
    async def create_key(
        self,
        session: AsyncSession,
        package_name: str,
        key_name: str,
        account_id: str,
        device_uuid: str,
        client_system: str,
    ) -> LlmApiKeyCreateResponse:
        await package_config_service.get_enabled_llm_config(session, package_name)
        plain_key = self._build_api_key(package_name, account_id, device_uuid)
        stmt = select(LlmApiKey).where(
            LlmApiKey.package_name == package_name,
            LlmApiKey.account_id == account_id,
            LlmApiKey.device_uuid == device_uuid,
        )
        item = (await session.execute(stmt)).scalar_one_or_none()
        if item:
            item.key_name = key_name
            item.client_system = client_system
            item.api_key = plain_key
            item.is_enable = True
        else:
            item = LlmApiKey(
                package_name=package_name,
                key_name=key_name,
                account_id=account_id,
                device_uuid=device_uuid,
                client_system=client_system,
                api_key=plain_key,
                is_enable=True,
            )
            session.add(item)
        await session.commit()
        await session.refresh(item)
        return LlmApiKeyCreateResponse(item=LlmApiKeyItem.model_validate(item), api_key=plain_key)

    async def list_keys(
        self,
        session: AsyncSession,
        package_name: str | None = None,
        account_id: str | None = None,
        device_uuid: str | None = None,
        client_system: str | None = None,
    ) -> list[LlmApiKeyItem]:
        stmt: Select[tuple[LlmApiKey]] = select(LlmApiKey).order_by(LlmApiKey.id.desc())
        if package_name:
            stmt = stmt.where(LlmApiKey.package_name == package_name)
        if account_id:
            stmt = stmt.where(LlmApiKey.account_id == account_id)
        if device_uuid:
            stmt = stmt.where(LlmApiKey.device_uuid == device_uuid)
        if client_system:
            stmt = stmt.where(LlmApiKey.client_system == client_system)
        result = await session.execute(stmt)
        return [LlmApiKeyItem.model_validate(item) for item in result.scalars().all()]

    async def revoke_key(self, session: AsyncSession, item_id: int) -> LlmApiKeyItem:
        item = await session.get(LlmApiKey, item_id)
        if not item:
            raise AppError("llm api key not found", code=404, status_code=404)
        item.is_enable = False
        await session.commit()
        await session.refresh(item)
        return LlmApiKeyItem.model_validate(item)

    async def verify_key(self, session: AsyncSession, api_key: str) -> LlmApiKey:
        stmt = select(LlmApiKey).where(LlmApiKey.api_key == api_key, LlmApiKey.is_enable.is_(True))
        item = (await session.execute(stmt)).scalar_one_or_none()
        if not item:
            raise AppError("invalid api key", code=403, status_code=403)
        item.last_used_time = datetime.now(timezone.utc)
        await session.commit()
        return item

    def _build_api_key(self, package_name: str, account_id: str, device_uuid: str) -> str:
        return f"{package_name}:{account_id}:{device_uuid}"


llm_api_key_service = LlmApiKeyService()
