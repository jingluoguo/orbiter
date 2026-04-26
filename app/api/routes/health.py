from fastapi import APIRouter

from app.schemas.common import ApiResponse
from app.services.health import health_service


router = APIRouter()


@router.get("/health", response_model=ApiResponse[dict])
async def health_check() -> ApiResponse[dict]:
    """返回服务整体健康状态，包括数据库、LLM 模块和内容安全模块。"""
    return ApiResponse.success(data=await health_service.check())
