from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.core.logging import get_logger
from app.db.models import PushRecord, PushStatus
from app.db.session import async_session_factory


logger = get_logger(__name__)


class SchedulerService:
    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler(timezone="UTC")
        self.started = False

    async def start(self) -> None:
        if not self.started:
            self.scheduler.start()
            self.started = True
            await self.restore_pending_jobs()

    async def shutdown(self) -> None:
        if self.started:
            self.scheduler.shutdown(wait=False)
            self.started = False

    def add_job(self, task_id: str, run_time: datetime) -> None:
        from app.services.push import push_service

        self.scheduler.add_job(
            push_service.execute_scheduled_push,
            "date",
            id=task_id,
            run_date=run_time,
            replace_existing=True,
            kwargs={"task_id": task_id},
        )
        logger.info("scheduled_job_added", extra={"task_id": task_id, "run_time": run_time.isoformat()})

    def remove_job(self, task_id: str) -> None:
        job = self.scheduler.get_job(task_id)
        if job:
            self.scheduler.remove_job(task_id)
            logger.info("scheduled_job_removed", extra={"task_id": task_id})

    async def restore_pending_jobs(self) -> None:
        from app.services.push import push_service

        now = datetime.now(timezone.utc)
        async with async_session_factory() as session:
            stmt = select(PushRecord).where(PushRecord.status == PushStatus.pending.value)
            result = await session.execute(stmt)
            for record in result.scalars().all():
                if record.schedule_time and record.schedule_time > now:
                    self.add_job(record.task_id, record.schedule_time)
                else:
                    await push_service.execute_scheduled_push(record.task_id)


scheduler_service = SchedulerService()
