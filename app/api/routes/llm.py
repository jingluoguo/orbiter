from datetime import datetime

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.schemas.common import ApiResponse
from app.schemas.llm import LlmGenerateRequest, LlmGenerateResponse, LlmRecordDetail, LlmRecordItem, LlmStatsOverview, LlmUsageGroupItem, LlmUsageTrendItem
from app.services.llm import llm_service


router = APIRouter(prefix="/llm")


@router.post("/generate", response_model=ApiResponse[LlmGenerateResponse])
async def generate_text(
    payload: LlmGenerateRequest,
    x_api_key: str = Header(..., alias="X-API-Key"),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[LlmGenerateResponse]:
    """发起一次大模型生成请求，调用方只需要传提示词标识和输入文本，应用和账号身份从 X-API-Key 自动解析。"""
    result = await llm_service.generate(session, payload, x_api_key)
    return ApiResponse.success(data=result, msg="llm generation completed")


@router.get("/record/list", response_model=ApiResponse[list[LlmRecordItem]])
async def list_records(
    package_name: str | None = Query(default=None),
    user_id: str | None = Query(default=None),
    model_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[LlmRecordItem]]:
    """分页查询大模型调用记录列表。"""
    items = await llm_service.list_records(
        session=session,
        package_name=package_name,
        user_id=user_id,
        model_type=model_type,
        status=status,
        limit=limit,
        offset=offset,
    )
    return ApiResponse.success(data=items)


@router.get("/record/detail", response_model=ApiResponse[LlmRecordDetail])
async def record_detail(
    record_id: int = Query(..., ge=1),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[LlmRecordDetail]:
    """查询单次大模型调用的完整输入、提示词、输出和 token 消耗明细。"""
    item = await llm_service.get_record_detail(session, record_id)
    return ApiResponse.success(data=item)


@router.get("/stat/overview", response_model=ApiResponse[LlmStatsOverview])
async def stat_overview(
    package_name: str | None = Query(default=None),
    user_id: str | None = Query(default=None),
    model_type: str | None = Query(default=None),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[LlmStatsOverview]:
    """查询大模型调用总览统计。"""
    data = await llm_service.get_stats_overview(
        session=session,
        package_name=package_name,
        user_id=user_id,
        model_type=model_type,
        start_time=start_time,
        end_time=end_time,
    )
    return ApiResponse.success(data=data)


@router.get("/stat/by-package", response_model=ApiResponse[list[LlmUsageGroupItem]])
async def stat_by_package(
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[LlmUsageGroupItem]]:
    """按应用包名聚合统计大模型调用次数和 token 消耗。"""
    data = await llm_service.group_usage_by_package(session, start_time=start_time, end_time=end_time)
    return ApiResponse.success(data=data)


@router.get("/stat/by-user", response_model=ApiResponse[list[LlmUsageGroupItem]])
async def stat_by_user(
    package_name: str | None = Query(default=None),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[LlmUsageGroupItem]]:
    """按用户维度聚合统计大模型调用次数和 token 消耗。"""
    data = await llm_service.group_usage_by_user(
        session,
        package_name=package_name,
        start_time=start_time,
        end_time=end_time,
    )
    return ApiResponse.success(data=data)


@router.get("/stat/by-model", response_model=ApiResponse[list[LlmUsageGroupItem]])
async def stat_by_model(
    package_name: str | None = Query(default=None),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[LlmUsageGroupItem]]:
    """按模型类型聚合统计大模型调用次数和 token 消耗。"""
    data = await llm_service.group_usage_by_model(
        session,
        package_name=package_name,
        start_time=start_time,
        end_time=end_time,
    )
    return ApiResponse.success(data=data)


@router.get("/stat/trend", response_model=ApiResponse[list[LlmUsageTrendItem]])
async def stat_trend(
    granularity: str = Query(...),
    package_name: str | None = Query(default=None),
    user_id: str | None = Query(default=None),
    model_type: str | None = Query(default=None),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[LlmUsageTrendItem]]:
    """按天、周或月查询大模型调用趋势。"""
    data = await llm_service.get_usage_trend(
        session=session,
        granularity=granularity,
        package_name=package_name,
        user_id=user_id,
        model_type=model_type,
        start_time=start_time,
        end_time=end_time,
    )
    return ApiResponse.success(data=data)
