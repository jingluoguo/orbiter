from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import settings
from app.schemas.common import ApiResponse


router = APIRouter()


@router.get("/health", response_model=ApiResponse[dict])
async def health_check() -> ApiResponse[dict]:
    return ApiResponse.success(
        data={
            "service": settings.app_name,
            "version": settings.app_version,
            "status": "ok",
            "time": datetime.now(timezone.utc),
        }
    )
