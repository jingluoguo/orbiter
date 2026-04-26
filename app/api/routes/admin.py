from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.schemas.common import ApiResponse
from app.schemas.package import (
    AppPackageConfigCreate,
    AppPackageConfigDelete,
    AppPackageConfigItem,
    AppPackageConfigUpdate,
)
from app.services.package_config import package_config_service


router = APIRouter(prefix="/admin/package")


@router.get("/list", response_model=ApiResponse[list[AppPackageConfigItem]])
async def list_packages(
    package_name: str | None = Query(default=None),
    is_enable: bool | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[AppPackageConfigItem]]:
    """查询应用包配置列表，可按包名和启用状态筛选。"""
    items = await package_config_service.list_configs(
        session=session,
        package_name=package_name,
        is_enable=is_enable,
    )
    return ApiResponse.success(data=items)


@router.post("/create", response_model=ApiResponse[AppPackageConfigItem])
async def create_package(
    payload: AppPackageConfigCreate,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[AppPackageConfigItem]:
    """创建新的应用包配置，用于推送和大模型能力鉴权。"""
    item = await package_config_service.create_config(session, payload)
    return ApiResponse.success(data=item, msg="package created")


@router.post("/update", response_model=ApiResponse[AppPackageConfigItem])
async def update_package(
    payload: AppPackageConfigUpdate,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[AppPackageConfigItem]:
    """更新已有应用包配置，例如启用状态、平台凭证或 LLM 开关。"""
    item = await package_config_service.update_config(session, payload)
    return ApiResponse.success(data=item, msg="package updated")


@router.post("/delete", response_model=ApiResponse[dict])
async def delete_package(
    payload: AppPackageConfigDelete,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[dict]:
    """删除指定应用包配置。"""
    await package_config_service.delete_config(session, payload.id)
    return ApiResponse.success(data={"id": payload.id}, msg="package deleted")
