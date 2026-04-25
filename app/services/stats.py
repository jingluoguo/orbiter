from datetime import datetime

from sqlalchemy import Select, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.db.models import PushRecord, PushStatus
from app.schemas.push import PushOverview, PushRecordDetail, PushRecordItem


class StatsService:
    async def get_overview(
        self,
        session: AsyncSession,
        package_name: str | None = None,
        device_type: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> PushOverview:
        stmt = select(
            func.count(PushRecord.id),
            func.sum(case((PushRecord.status == PushStatus.success.value, 1), else_=0)),
            func.sum(case((PushRecord.status == PushStatus.failed.value, 1), else_=0)),
            func.sum(case((PushRecord.status == PushStatus.cancelled.value, 1), else_=0)),
            func.sum(case((PushRecord.status == PushStatus.pending.value, 1), else_=0)),
            func.sum(case((PushRecord.is_reach.is_(True), 1), else_=0)),
        )
        stmt = self._apply_filters(stmt, package_name, device_type, None, start_time, end_time)
        row = (await session.execute(stmt)).one()

        total_count = int(row[0] or 0)
        success_count = int(row[1] or 0)
        failed_count = int(row[2] or 0)
        cancelled_count = int(row[3] or 0)
        pending_count = int(row[4] or 0)
        reach_count = int(row[5] or 0)

        valid_exec_total = max(success_count + failed_count, 0)
        success_rate = (success_count / valid_exec_total) if valid_exec_total else 0.0
        reach_rate = (reach_count / total_count) if total_count else 0.0
        return PushOverview(
            total_count=total_count,
            success_count=success_count,
            failed_count=failed_count,
            cancelled_count=cancelled_count,
            pending_count=pending_count,
            success_rate=round(success_rate, 4),
            reach_rate=round(reach_rate, 4),
        )

    async def list_records(
        self,
        session: AsyncSession,
        package_name: str | None = None,
        device_type: str | None = None,
        status: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[PushRecordItem]:
        stmt: Select[tuple[PushRecord]] = select(PushRecord).order_by(PushRecord.id.desc()).limit(limit).offset(offset)
        stmt = self._apply_filters(stmt, package_name, device_type, status, start_time, end_time)
        result = await session.execute(stmt)
        return [PushRecordItem.model_validate(item) for item in result.scalars().all()]

    async def get_record_detail(self, session: AsyncSession, record_id: int) -> PushRecordDetail:
        item = await session.get(PushRecord, record_id)
        if not item:
            raise AppError("record not found", code=404, status_code=404)
        return PushRecordDetail.model_validate(item)

    def _apply_filters(
        self,
        stmt,
        package_name: str | None,
        device_type: str | None,
        status: str | None,
        start_time: datetime | None,
        end_time: datetime | None,
    ):
        if package_name:
            stmt = stmt.where(PushRecord.package_name == package_name)
        if device_type:
            stmt = stmt.where(PushRecord.device_type == device_type)
        if status:
            stmt = stmt.where(PushRecord.status == status)
        if start_time:
            stmt = stmt.where(PushRecord.create_time >= start_time)
        if end_time:
            stmt = stmt.where(PushRecord.create_time <= end_time)
        return stmt


stats_service = StatsService()
