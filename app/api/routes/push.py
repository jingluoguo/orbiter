from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.schemas.common import ApiResponse
from app.schemas.push import (
    PushCancelRequest,
    PushRecordDetail,
    PushRecordItem,
    PushSendRequest,
    PushSendResponse,
    PushTaskInfo,
    PushOverview,
)
from app.services.push import push_service
from app.services.stats import stats_service


router = APIRouter(prefix="/push")


@router.post("/send", response_model=ApiResponse[PushSendResponse])
async def send_push(
    payload: PushSendRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[PushSendResponse]:
    result = await push_service.send_push(session, payload)
    return ApiResponse.success(data=result, msg="push accepted")


@router.get("/task/info", response_model=ApiResponse[PushTaskInfo])
async def get_task_info(
    task_id: str = Query(...),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[PushTaskInfo]:
    result = await push_service.get_task_info(session, task_id)
    return ApiResponse.success(data=result)


@router.post("/task/cancel", response_model=ApiResponse[PushTaskInfo])
async def cancel_task(
    payload: PushCancelRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[PushTaskInfo]:
    result = await push_service.cancel_task(session, payload)
    return ApiResponse.success(data=result, msg="task cancelled")


@router.get("/stat/overview", response_model=ApiResponse[PushOverview])
async def stat_overview(
    package_name: str | None = Query(default=None),
    device_type: str | None = Query(default=None),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[PushOverview]:
    data = await stats_service.get_overview(
        session=session,
        package_name=package_name,
        device_type=device_type,
        start_time=start_time,
        end_time=end_time,
    )
    return ApiResponse.success(data=data)


@router.get("/record/list", response_model=ApiResponse[list[PushRecordItem]])
async def list_records(
    package_name: str | None = Query(default=None),
    device_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[list[PushRecordItem]]:
    items = await stats_service.list_records(
        session=session,
        package_name=package_name,
        device_type=device_type,
        status=status,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
        offset=offset,
    )
    return ApiResponse.success(data=items)


@router.get("/record/detail", response_model=ApiResponse[PushRecordDetail])
async def record_detail(
    record_id: int = Query(..., ge=1),
    session: AsyncSession = Depends(get_db_session),
) -> ApiResponse[PushRecordDetail]:
    item = await stats_service.get_record_detail(session, record_id)
    return ApiResponse.success(data=item)
