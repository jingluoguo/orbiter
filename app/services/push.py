from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.db.models import PushRecord, PushStatus, PushType
from app.db.session import async_session_factory
from app.schemas.push import PushCancelRequest, PushSendRequest, PushSendResponse, PushTaskInfo
from app.services.package_config import package_config_service
from app.services.push_adapters import push_adapter_factory
from app.services.scheduler import scheduler_service


logger = get_logger(__name__)


class PushService:
    async def send_push(self, session: AsyncSession, payload: PushSendRequest) -> PushSendResponse:
        config = await package_config_service.get_enabled_config(
            session, payload.package_name, payload.device_type.value
        )

        schedule_time = self._resolve_schedule_time(payload)
        push_type = PushType.schedule if schedule_time else PushType.instant
        task_id = uuid4().hex
        record = PushRecord(
            task_id=task_id,
            package_name=config.package_name,
            app_name=config.app_name,
            device_type=payload.device_type.value,
            device_token=payload.token,
            title=payload.title,
            content=payload.content,
            extra=payload.extra,
            push_type=push_type.value,
            schedule_time=schedule_time,
            status=PushStatus.pending.value,
        )
        session.add(record)
        await session.flush()

        if push_type == PushType.schedule:
            await session.commit()
            scheduler_service.add_job(task_id, schedule_time) # type: ignore
            return PushSendResponse(
                task_id=task_id,
                push_type=push_type,
                status=PushStatus.pending,
                schedule_time=schedule_time,
            )

        result = await self._safe_deliver_record(record, config)
        await session.commit()
        return PushSendResponse(
            task_id=task_id,
            push_type=push_type,
            status=PushStatus.success if result.success else PushStatus.failed, # type: ignore
            schedule_time=None,
        )

    async def execute_scheduled_push(self, task_id: str) -> None:
        async with async_session_factory() as session:
            stmt = select(PushRecord).where(PushRecord.task_id == task_id)
            record = (await session.execute(stmt)).scalar_one_or_none()
            if not record or record.status != PushStatus.pending.value:
                return

            config = await package_config_service.get_enabled_config(
                session, record.package_name, record.device_type or ""
            )
            await self._safe_deliver_record(record, config)
            await session.commit()

    async def get_task_info(self, session: AsyncSession, task_id: str) -> PushTaskInfo:
        record = await self._get_record_by_task_id(session, task_id)
        return PushTaskInfo(
            task_id=record.task_id,
            package_name=record.package_name,
            device_type=record.device_type,
            status=record.status,
            push_type=record.push_type,
            schedule_time=record.schedule_time,
            execute_time=record.execute_time,
            fail_reason=record.fail_reason,
        )

    async def cancel_task(self, session: AsyncSession, payload: PushCancelRequest) -> PushTaskInfo:
        record = await self._get_record_by_task_id(session, payload.task_id)
        if record.package_name != payload.package_name:
            raise AppError("task does not belong to package", code=403, status_code=403)
        if record.status != PushStatus.pending.value:
            raise AppError("task is not cancellable", code=400, status_code=400)

        record.status = PushStatus.cancelled.value
        record.fail_reason = "cancelled by user"
        scheduler_service.remove_job(record.task_id)
        await session.commit()
        return await self.get_task_info(session, payload.task_id)

    async def _get_record_by_task_id(self, session: AsyncSession, task_id: str) -> PushRecord:
        stmt = select(PushRecord).where(PushRecord.task_id == task_id)
        record = (await session.execute(stmt)).scalar_one_or_none()
        if not record:
            raise AppError("task not found", code=404, status_code=404)
        return record

    async def _deliver_record(self, record: PushRecord, config) -> object:
        adapter = push_adapter_factory.get_adapter(record.device_type or "")
        result = await adapter.send(
            package_name=record.package_name,
            config=config,
            token=record.device_token,
            title=record.title,
            content=record.content,
            extra=record.extra,
        )
        record.execute_time = datetime.now(timezone.utc)
        record.status = PushStatus.success.value if result.success else PushStatus.failed.value
        record.fail_reason = result.fail_reason
        record.is_reach = result.reach
        logger.info(
            "push_delivered",
            extra={
                "task_id": record.task_id,
                "package_name": record.package_name,
                "device_type": record.device_type,
                "status": record.status,
            },
        )
        return result

    async def _safe_deliver_record(self, record: PushRecord, config) -> object:
        try:
            return await self._deliver_record(record, config)
        except Exception as exc:
            record.execute_time = datetime.now(timezone.utc)
            record.status = PushStatus.failed.value
            record.fail_reason = str(exc)
            record.is_reach = False
            logger.exception("push_delivery_failed", extra={"task_id": record.task_id})

            class FailedResult:
                success = False

            return FailedResult()

    def _resolve_schedule_time(self, payload: PushSendRequest) -> datetime | None:
        now = datetime.now(timezone.utc)
        schedule_time = payload.schedule_time
        if payload.delay_seconds is not None:
            schedule_time = now + timedelta(seconds=payload.delay_seconds)

        if schedule_time is None:
            return None

        if schedule_time <= now:
            raise AppError("schedule time must be in the future")

        if schedule_time > now + timedelta(days=settings.push_max_schedule_day):
            raise AppError("schedule time exceeds max allowed range")

        return schedule_time.astimezone(timezone.utc)


push_service = PushService()
