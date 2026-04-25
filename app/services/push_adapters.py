import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import jwt

from app.core.exceptions import AppError
from app.core.config import settings
from app.core.logging import get_logger


logger = get_logger(__name__)


@dataclass
class PushAdapterResult:
    success: bool
    reach: bool
    fail_reason: str | None = None


class BasePushAdapter:
    async def send(self, **kwargs: object) -> PushAdapterResult:
        raise NotImplementedError

    def require_fields(self, config: Any, fields: list[str]) -> None:
        missing = [field for field in fields if not getattr(config, field, None)]
        if missing:
            raise AppError(f"missing channel config fields: {', '.join(missing)}", code=400, status_code=400)

    async def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        http2: bool = False,
    ) -> httpx.Response:
        async with httpx.AsyncClient(timeout=15.0, http2=http2) as client:
            response = await client.request(method, url, headers=headers, json=json_body, data=data)
        return response


class MockPushAdapter(BasePushAdapter):
    async def send(self, **_: object) -> PushAdapterResult:
        return PushAdapterResult(success=True, reach=True)


class FcmPushAdapter(BasePushAdapter):
    token_url = "https://oauth2.googleapis.com/token"

    async def send(self, **kwargs: object) -> PushAdapterResult:
        config = kwargs["config"]
        token = str(kwargs["token"])
        title = str(kwargs["title"])
        content = str(kwargs["content"])
        extra = kwargs.get("extra")

        self.require_fields(config, ["fcm_project_id", "fcm_service_account_json"])
        access_token = await self._fetch_access_token(config.fcm_service_account_json)
        url = f"https://fcm.googleapis.com/v1/projects/{config.fcm_project_id}/messages:send"
        payload = {
            "message": {
                "token": token,
                "notification": {"title": title, "body": content},
                "data": {k: str(v) for k, v in (extra or {}).items()},
            }
        }
        response = await self.request(
            "POST",
            url,
            headers={"Authorization": f"Bearer {access_token}"},
            json_body=payload,
        )
        if response.is_success:
            return PushAdapterResult(success=True, reach=True)
        logger.warning("fcm_push_failed", extra={"status_code": response.status_code, "body": response.text[:500]})
        return PushAdapterResult(success=False, reach=False, fail_reason=f"fcm error: {response.text}")

    async def _fetch_access_token(self, service_account_json: str) -> str:
        info = json.loads(service_account_json)
        required = ["client_email", "private_key", "token_uri"]
        missing = [key for key in required if not info.get(key)]
        if missing:
            raise AppError(f"invalid fcm service account json: missing {', '.join(missing)}")

        now = datetime.now(timezone.utc)
        assertion = jwt.encode(
            {
                "iss": info["client_email"],
                "scope": "https://www.googleapis.com/auth/firebase.messaging",
                "aud": info.get("token_uri", self.token_url),
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=55)).timestamp()),
            },
            info["private_key"],
            algorithm="RS256",
        )
        response = await self.request(
            "POST",
            info.get("token_uri", self.token_url),
            data={
                "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                "assertion": assertion,
            },
        )
        if not response.is_success:
            raise AppError(f"fcm oauth token fetch failed: {response.text}", code=502, status_code=502)
        token = response.json().get("access_token")
        if not token:
            raise AppError("fcm oauth token missing access_token", code=502, status_code=502)
        return token


class ApnsPushAdapter(BasePushAdapter):
    production_url = "https://api.push.apple.com"
    sandbox_url = "https://api.sandbox.push.apple.com"

    async def send(self, **kwargs: object) -> PushAdapterResult:
        config = kwargs["config"]
        token = str(kwargs["token"])
        title = str(kwargs["title"])
        content = str(kwargs["content"])
        extra = kwargs.get("extra")

        self.require_fields(config, ["apns_key_id", "apns_team_id", "apns_bundle_id"])
        auth_key = self._resolve_auth_key(config.apns_auth_key, config.apns_cert_path)
        auth_token = self._build_auth_token(
            team_id=config.apns_team_id,
            key_id=config.apns_key_id,
            auth_key=auth_key,
        )
        base_url = self.sandbox_url if config.apns_use_sandbox else self.production_url
        payload = {
            "aps": {
                "alert": {"title": title, "body": content},
                "sound": "default",
            }
        }
        if extra:
            payload.update(extra)
        response = await self.request(
            "POST",
            f"{base_url}/3/device/{token}",
            headers={
                "authorization": f"bearer {auth_token}",
                "apns-topic": config.apns_bundle_id,
                "apns-push-type": "alert",
                "content-type": "application/json",
            },
            json_body=payload,
            http2=True,
        )
        if response.is_success:
            return PushAdapterResult(success=True, reach=True)
        logger.warning("apns_push_failed", extra={"status_code": response.status_code, "body": response.text[:500]})
        return PushAdapterResult(success=False, reach=False, fail_reason=f"apns error: {response.text}")

    def _resolve_auth_key(self, auth_key: str | None, cert_path: str | None) -> str:
        if auth_key:
            return auth_key
        if cert_path:
            path = Path(cert_path)
            if path.exists():
                return path.read_text(encoding="utf-8")
        raise AppError("missing APNs auth key content or cert path", code=400, status_code=400)

    def _build_auth_token(self, *, team_id: str, key_id: str, auth_key: str) -> str:
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {"iss": team_id, "iat": int(now.timestamp())},
            auth_key,
            algorithm="ES256",
            headers={"alg": "ES256", "kid": key_id},
        )


class HarmonyPushAdapter(BasePushAdapter):
    default_token_url = "https://oauth-login.cloud.huawei.com/oauth2/v3/token"
    default_push_url = "https://push-api.cloud.huawei.com/v1/{app_id}/messages:send"

    async def send(self, **kwargs: object) -> PushAdapterResult:
        config = kwargs["config"]
        token = str(kwargs["token"])
        title = str(kwargs["title"])
        content = str(kwargs["content"])
        extra = kwargs.get("extra")

        self.require_fields(config, ["harmony_app_id", "harmony_client_id", "harmony_client_secret"])
        access_token = await self._fetch_access_token(config)
        push_url = (config.harmony_push_url or self.default_push_url).format(app_id=config.harmony_app_id)
        payload = {
            "validate_only": False,
            "message": {
                "token": [token],
                "notification": {"title": title, "body": content},
                "data": json.dumps(extra or {}, ensure_ascii=False),
            },
        }
        response = await self.request(
            "POST",
            push_url,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json_body=payload,
        )
        if response.is_success:
            return PushAdapterResult(success=True, reach=True)
        logger.warning("harmony_push_failed", extra={"status_code": response.status_code, "body": response.text[:500]})
        return PushAdapterResult(success=False, reach=False, fail_reason=f"harmony error: {response.text}")

    async def _fetch_access_token(self, config: Any) -> str:
        token_url = config.harmony_token_url or self.default_token_url
        response = await self.request(
            "POST",
            token_url,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "grant_type": "client_credentials",
                "client_id": config.harmony_client_id,
                "client_secret": config.harmony_client_secret,
            },
        )
        if not response.is_success:
            raise AppError(f"harmony oauth token fetch failed: {response.text}", code=502, status_code=502)
        token = response.json().get("access_token")
        if not token:
            raise AppError("harmony oauth token missing access_token", code=502, status_code=502)
        return token


class PushAdapterFactory:
    def get_adapter(self, platform: str) -> BasePushAdapter:
        if settings.push_channel_mode == "mock":
            return MockPushAdapter()
        if platform == "android":
            return FcmPushAdapter()
        if platform == "ios":
            return ApnsPushAdapter()
        if platform == "harmony":
            return HarmonyPushAdapter()
        raise AppError(f"unsupported push platform: {platform}", code=400, status_code=400)


push_adapter_factory = PushAdapterFactory()
