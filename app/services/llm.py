from datetime import datetime
from uuid import uuid4

import httpx
from sqlalchemy import Select, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.db.models import LlmCallStatus, LlmRecord
from app.schemas.llm import (
    LlmGenerateRequest,
    LlmGenerateResponse,
    LlmRecordDetail,
    LlmRecordItem,
    LlmStatsOverview,
    LlmUsageGroupItem,
    LlmUsageTrendItem,
)
from app.services.llm_api_key import llm_api_key_service
from app.services.package_config import package_config_service
from app.services.prompt_template import prompt_template_service
from app.services.safety import safety_service


logger = get_logger(__name__)


class LlmService:
    async def generate(
        self,
        session: AsyncSession,
        payload: LlmGenerateRequest,
        api_key: str,
    ) -> LlmGenerateResponse:
        if not settings.llm_enable:
            raise AppError("llm module is disabled", code=403, status_code=403)

        await package_config_service.get_enabled_llm_config(session, payload.package_name)
        api_key_item = await llm_api_key_service.verify_key(session, payload.package_name, api_key)

        prompt = None
        model_name = payload.model_name or self._get_default_model()
        model_type = payload.model_type
        system_prompt = None
        prompt_text = payload.input_text
        if payload.prompt_key:
            prompt = await prompt_template_service.get_active_prompt(session, payload.package_name, payload.prompt_key)
            model_name = prompt.model_name or model_name
            model_type = prompt.model_type or model_type
            system_prompt = prompt.system_prompt
            prompt_text = self._render_prompt(prompt.user_prompt_template, payload.input_text)

        safety_result = await safety_service.scan_texts(
            session,
            [payload.input_text, prompt_text, system_prompt or ""],
        )

        record = LlmRecord(
            trace_id=uuid4().hex,
            package_name=payload.package_name,
            user_id=payload.user_id,
            api_key_id=api_key_item.id,
            prompt_id=prompt.id if prompt else None,
            prompt_key=payload.prompt_key,
            model_name=model_name,
            model_type=model_type,
            request_messages=[item.model_dump() for item in payload.messages] if payload.messages else None,
            request_metadata=payload.metadata,
            user_input=payload.input_text,
            prompt_text=prompt_text,
            system_prompt=system_prompt,
            safety_result=safety_result,
            status=LlmCallStatus.blocked.value if safety_result["blocked"] else LlmCallStatus.failed.value,
        )
        session.add(record)
        await session.flush()

        if safety_result["blocked"]:
            record.output_text = "request blocked by content safety rules"
            record.fail_reason = "content blocked"
            await session.commit()
            return LlmGenerateResponse(
                trace_id=record.trace_id,
                package_name=record.package_name,
                user_id=record.user_id,
                model_name=record.model_name,
                model_type=record.model_type,
                output_text=record.output_text,
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                status=record.status,
                blocked=True,
            )

        try:
            provider_result = await self._call_provider(
                model_name=model_name,
                system_prompt=system_prompt,
                prompt_text=prompt_text,
                messages=record.request_messages,
            )
            record.output_text = provider_result["output_text"]
            record.output_raw = provider_result["output_raw"]
            record.prompt_tokens = provider_result["prompt_tokens"]
            record.completion_tokens = provider_result["completion_tokens"]
            record.total_tokens = provider_result["total_tokens"]
            record.status = LlmCallStatus.success.value
            await session.commit()
        except Exception as exc:
            record.status = LlmCallStatus.failed.value
            record.fail_reason = str(exc)
            await session.commit()
            logger.exception("llm_generate_failed", extra={"trace_id": record.trace_id})
            raise AppError("llm generate failed", code=500, status_code=500) from exc

        return LlmGenerateResponse(
            trace_id=record.trace_id,
            package_name=record.package_name,
            user_id=record.user_id,
            model_name=record.model_name,
            model_type=record.model_type,
            output_text=record.output_text or "",
            prompt_tokens=record.prompt_tokens,
            completion_tokens=record.completion_tokens,
            total_tokens=record.total_tokens,
            status=record.status,
        )

    async def list_records(
        self,
        session: AsyncSession,
        package_name: str | None = None,
        user_id: str | None = None,
        model_type: str | None = None,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[LlmRecordItem]:
        stmt: Select[tuple[LlmRecord]] = select(LlmRecord).order_by(LlmRecord.id.desc()).limit(limit).offset(offset)
        if package_name:
            stmt = stmt.where(LlmRecord.package_name == package_name)
        if user_id:
            stmt = stmt.where(LlmRecord.user_id == user_id)
        if model_type:
            stmt = stmt.where(LlmRecord.model_type == model_type)
        if status:
            stmt = stmt.where(LlmRecord.status == status)
        result = await session.execute(stmt)
        return [LlmRecordItem.model_validate(item) for item in result.scalars().all()]

    async def get_record_detail(self, session: AsyncSession, record_id: int) -> LlmRecordDetail:
        item = await session.get(LlmRecord, record_id)
        if not item:
            raise AppError("llm record not found", code=404, status_code=404)
        return LlmRecordDetail.model_validate(item)

    async def get_stats_overview(
        self,
        session: AsyncSession,
        package_name: str | None = None,
        user_id: str | None = None,
        model_type: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> LlmStatsOverview:
        stmt = select(
            func.count(LlmRecord.id),
            func.sum(case((LlmRecord.status == LlmCallStatus.success.value, 1), else_=0)),
            func.sum(case((LlmRecord.status == LlmCallStatus.blocked.value, 1), else_=0)),
            func.sum(case((LlmRecord.status == LlmCallStatus.failed.value, 1), else_=0)),
            func.sum(LlmRecord.total_tokens),
            func.sum(LlmRecord.prompt_tokens),
            func.sum(LlmRecord.completion_tokens),
        )
        stmt = self._apply_stats_filters(stmt, package_name, user_id, model_type, start_time, end_time)
        row = (await session.execute(stmt)).one()
        return LlmStatsOverview(
            total_calls=int(row[0] or 0),
            success_calls=int(row[1] or 0),
            blocked_calls=int(row[2] or 0),
            failed_calls=int(row[3] or 0),
            total_tokens=int(row[4] or 0),
            prompt_tokens=int(row[5] or 0),
            completion_tokens=int(row[6] or 0),
        )

    async def group_usage_by_package(
        self, session: AsyncSession, start_time: datetime | None = None, end_time: datetime | None = None
    ) -> list[LlmUsageGroupItem]:
        stmt = (
            select(LlmRecord.package_name, func.count(LlmRecord.id), func.sum(LlmRecord.total_tokens))
            .group_by(LlmRecord.package_name)
            .order_by(func.sum(LlmRecord.total_tokens).desc())
        )
        stmt = self._apply_stats_filters(stmt, None, None, None, start_time, end_time)
        rows = (await session.execute(stmt)).all()
        return [LlmUsageGroupItem(dimension=row[0], call_count=int(row[1]), total_tokens=int(row[2] or 0)) for row in rows]

    async def group_usage_by_user(
        self, session: AsyncSession, package_name: str | None = None, start_time: datetime | None = None, end_time: datetime | None = None
    ) -> list[LlmUsageGroupItem]:
        stmt = (
            select(LlmRecord.user_id, func.count(LlmRecord.id), func.sum(LlmRecord.total_tokens))
            .group_by(LlmRecord.user_id)
            .order_by(func.sum(LlmRecord.total_tokens).desc())
        )
        stmt = self._apply_stats_filters(stmt, package_name, None, None, start_time, end_time)
        rows = (await session.execute(stmt)).all()
        return [LlmUsageGroupItem(dimension=row[0], call_count=int(row[1]), total_tokens=int(row[2] or 0)) for row in rows]

    async def group_usage_by_model(
        self, session: AsyncSession, package_name: str | None = None, start_time: datetime | None = None, end_time: datetime | None = None
    ) -> list[LlmUsageGroupItem]:
        stmt = (
            select(LlmRecord.model_type, func.count(LlmRecord.id), func.sum(LlmRecord.total_tokens))
            .group_by(LlmRecord.model_type)
            .order_by(func.sum(LlmRecord.total_tokens).desc())
        )
        stmt = self._apply_stats_filters(stmt, package_name, None, None, start_time, end_time)
        rows = (await session.execute(stmt)).all()
        return [LlmUsageGroupItem(dimension=row[0], call_count=int(row[1]), total_tokens=int(row[2] or 0)) for row in rows]

    async def get_usage_trend(
        self,
        session: AsyncSession,
        granularity: str,
        package_name: str | None = None,
        user_id: str | None = None,
        model_type: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> list[LlmUsageTrendItem]:
        if granularity not in {"day", "week", "month"}:
            raise AppError("granularity must be one of day/week/month")
        bucket = func.date_trunc(granularity, LlmRecord.create_time)
        stmt = (
            select(bucket.label("bucket"), func.count(LlmRecord.id), func.sum(LlmRecord.total_tokens))
            .group_by(bucket)
            .order_by(bucket.asc())
        )
        stmt = self._apply_stats_filters(stmt, package_name, user_id, model_type, start_time, end_time)
        rows = (await session.execute(stmt)).all()
        return [
            LlmUsageTrendItem(bucket=row[0], call_count=int(row[1]), total_tokens=int(row[2] or 0))
            for row in rows
        ]

    def _apply_stats_filters(
        self,
        stmt,
        package_name: str | None,
        user_id: str | None,
        model_type: str | None,
        start_time: datetime | None,
        end_time: datetime | None,
    ):
        if package_name:
            stmt = stmt.where(LlmRecord.package_name == package_name)
        if user_id:
            stmt = stmt.where(LlmRecord.user_id == user_id)
        if model_type:
            stmt = stmt.where(LlmRecord.model_type == model_type)
        if start_time:
            stmt = stmt.where(LlmRecord.create_time >= start_time)
        if end_time:
            stmt = stmt.where(LlmRecord.create_time <= end_time)
        return stmt

    def _render_prompt(self, template: str, input_text: str) -> str:
        if "{input}" in template:
            return template.format(input=input_text)
        return f"{template}\n\n{input_text}"

    async def _call_provider(
        self,
        model_name: str,
        system_prompt: str | None,
        prompt_text: str,
        messages: list[dict] | None,
    ) -> dict:
        if settings.llm_provider_mode == "mock":
            output_text = f"[mock:{model_name}] {prompt_text[:200]}"
            prompt_tokens = max(len((system_prompt or "") + prompt_text) // 4, 1)
            completion_tokens = max(len(output_text) // 4, 1)
            return {
                "output_text": output_text,
                "output_raw": {"mode": "mock"},
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            }

        if settings.llm_provider_mode not in {"openai_compatible", "aliyun_bailian"}:
            raise AppError("unsupported llm provider mode", code=500, status_code=500)
        base_url, provider_api_key = self._get_provider_connection()
        if not provider_api_key:
            raise AppError("llm api key is not configured", code=500, status_code=500)

        request_messages: list[dict] = []
        if system_prompt:
            request_messages.append({"role": "system", "content": system_prompt})
        if messages:
            request_messages.extend(messages)
        else:
            request_messages.append({"role": "user", "content": prompt_text})

        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {provider_api_key}"},
                json={"model": model_name, "messages": request_messages},
            )
        response.raise_for_status()
        data = response.json()
        choice = data["choices"][0]["message"]["content"]
        if isinstance(choice, list):
            output_text = "".join(item.get("text", "") for item in choice if isinstance(item, dict))
        else:
            output_text = choice
        usage = data.get("usage", {})
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))
        total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens))
        return {
            "output_text": output_text,
            "output_raw": data,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
        }

    def _get_provider_connection(self) -> tuple[str, str | None]:
        if settings.llm_provider_mode == "aliyun_bailian":
            return settings.bailian_base_url, settings.bailian_api_key
        return settings.llm_base_url, settings.llm_api_key

    def _get_default_model(self) -> str:
        if settings.llm_provider_mode == "aliyun_bailian":
            return settings.bailian_default_model
        return settings.llm_default_model


llm_service = LlmService()
