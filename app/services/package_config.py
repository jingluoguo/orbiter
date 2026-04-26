from sqlalchemy import Select, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.db.models import AppPackageConfig
from app.schemas.package import AppPackageConfigCreate, AppPackageConfigItem, AppPackageConfigUpdate


class PackageConfigService:
    async def list_configs(
        self,
        session: AsyncSession,
        package_name: str | None = None,
        is_enable: bool | None = None,
    ) -> list[AppPackageConfigItem]:
        stmt: Select[tuple[AppPackageConfig]] = select(AppPackageConfig).order_by(AppPackageConfig.id.desc())
        if package_name:
            stmt = stmt.where(AppPackageConfig.package_name == package_name)
        if is_enable is not None:
            stmt = stmt.where(AppPackageConfig.is_enable == is_enable)
        result = await session.execute(stmt)
        return [AppPackageConfigItem.model_validate(item) for item in result.scalars().all()]

    async def create_config(
        self, session: AsyncSession, payload: AppPackageConfigCreate
    ) -> AppPackageConfigItem:
        exists_stmt = select(AppPackageConfig).where(
            AppPackageConfig.package_name == payload.package_name,
            AppPackageConfig.platform == payload.platform.value,
        )
        exists = (await session.execute(exists_stmt)).scalar_one_or_none()
        if exists:
            raise AppError("package config already exists", code=409, status_code=409)

        item = AppPackageConfig(
            package_name=payload.package_name,
            app_name=payload.app_name,
            platform=payload.platform.value,
            fcm_key=payload.fcm_key,
            fcm_project_id=payload.fcm_project_id,
            fcm_service_account_json=payload.fcm_service_account_json,
            apns_key_id=payload.apns_key_id,
            apns_team_id=payload.apns_team_id,
            apns_cert_path=payload.apns_cert_path,
            apns_bundle_id=payload.apns_bundle_id,
            apns_auth_key=payload.apns_auth_key,
            apns_use_sandbox=payload.apns_use_sandbox,
            harmony_app_id=payload.harmony_app_id,
            harmony_client_id=payload.harmony_client_id,
            harmony_client_secret=payload.harmony_client_secret,
            harmony_token_url=payload.harmony_token_url,
            harmony_push_url=payload.harmony_push_url,
            is_enable=payload.is_enable,
            llm_enable=payload.llm_enable,
        )
        session.add(item)
        await session.commit()
        await session.refresh(item)
        return AppPackageConfigItem.model_validate(item)

    async def update_config(
        self, session: AsyncSession, payload: AppPackageConfigUpdate
    ) -> AppPackageConfigItem:
        item = await session.get(AppPackageConfig, payload.id)
        if not item:
            raise AppError("package config not found", code=404, status_code=404)

        for field, value in payload.model_dump(exclude_unset=True).items():
            if field != "id":
                setattr(item, field, value)

        await session.commit()
        await session.refresh(item)
        return AppPackageConfigItem.model_validate(item)

    async def delete_config(self, session: AsyncSession, item_id: int) -> None:
        item = await session.get(AppPackageConfig, item_id)
        if not item:
            raise AppError("package config not found", code=404, status_code=404)
        await session.execute(delete(AppPackageConfig).where(AppPackageConfig.id == item_id))
        await session.commit()

    async def get_enabled_config(
        self, session: AsyncSession, package_name: str, platform: str
    ) -> AppPackageConfig:
        stmt = select(AppPackageConfig).where(
            AppPackageConfig.package_name == package_name,
            AppPackageConfig.platform == platform,
            AppPackageConfig.is_enable.is_(True),
        )
        item = (await session.execute(stmt)).scalar_one_or_none()
        if not item:
            raise AppError("package not allowed", code=403, status_code=403)
        return item

    async def get_enabled_llm_config(self, session: AsyncSession, package_name: str) -> AppPackageConfig:
        stmt = (
            select(AppPackageConfig)
            .where(
                AppPackageConfig.package_name == package_name,
                AppPackageConfig.is_enable.is_(True),
                AppPackageConfig.llm_enable.is_(True),
            )
            .order_by(AppPackageConfig.id.asc())
        )
        item = (await session.execute(stmt)).scalars().first()
        if not item:
            raise AppError("llm access is not enabled for package", code=403, status_code=403)
        return item


package_config_service = PackageConfigService()
