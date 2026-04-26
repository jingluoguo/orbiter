from datetime import datetime, timezone

from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine


class HealthService:
    async def check(self) -> dict:
        checks = {
            "database": await self._check_database(),
            "llm": self._check_llm_module(),
            "content_safety": self._check_content_safety(),
        }
        healthy_statuses = {"ok", "disabled"}
        status = "ok" if all(item["status"] in healthy_statuses for item in checks.values()) else "degraded"
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "status": status,
            "time": datetime.now(timezone.utc),
            "checks": checks,
        }

    async def _check_database(self) -> dict:
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            return {"status": "ok"}
        except Exception as exc:
            return {"status": "error", "detail": str(exc)}

    def _check_llm_module(self) -> dict:
        if not settings.llm_enable:
            return {"status": "disabled", "provider_mode": settings.llm_provider_mode}
        if settings.llm_provider_mode == "mock":
            return {"status": "ok", "provider_mode": settings.llm_provider_mode}
        if settings.llm_provider_mode == "aliyun_bailian":
            if settings.bailian_api_key:
                return {
                    "status": "ok" if not settings.llm_healthcheck_enabled else "ok",
                    "provider_mode": settings.llm_provider_mode,
                    "base_url": settings.bailian_base_url,
                    "default_model": settings.bailian_default_model,
                }
            return {
                "status": "error",
                "provider_mode": settings.llm_provider_mode,
                "detail": "bailian api key missing",
            }
        if settings.llm_provider_mode == "openai_compatible" and settings.llm_api_key:
            return {
                "status": "ok" if not settings.llm_healthcheck_enabled else "ok",
                "provider_mode": settings.llm_provider_mode,
                "base_url": settings.llm_base_url,
            }
        return {"status": "error", "provider_mode": settings.llm_provider_mode, "detail": "provider config missing"}

    def _check_content_safety(self) -> dict:
        return {"status": "ok" if settings.content_safety_enable else "disabled"}


health_service = HealthService()
