import asyncio
import os
from datetime import datetime, timedelta, timezone

import httpx


BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000/api/v1")


async def ensure_package(client: httpx.AsyncClient, payload: dict) -> None:
    response = await client.post(f"{BASE_URL}/admin/package/create", json=payload)
    if response.status_code == 200:
        print("created package:", payload["package_name"], payload["platform"])
        return
    data = response.json()
    if data.get("code") == 409:
        print("package exists:", payload["package_name"], payload["platform"])
        return
    raise RuntimeError(f"create package failed: {response.status_code} {response.text}")


async def send_demo_pushes(client: httpx.AsyncClient) -> None:
    schedule_time = (datetime.now(timezone.utc) + timedelta(minutes=3)).isoformat()
    payloads = [
        {
            "package_name": "com.orbiter.demo",
            "device_type": "android",
            "token": "demo-token-android-001",
            "title": "Android 即时推送",
            "content": "来自 PostgreSQL demo 初始化脚本",
            "extra": {"channel": "seed_demo", "kind": "instant"},
        },
        {
            "package_name": "com.orbiter.demo",
            "device_type": "ios",
            "token": "demo-token-ios-001",
            "title": "iOS 定时推送",
            "content": "3 分钟后执行",
            "schedule_time": schedule_time,
            "extra": {"channel": "seed_demo", "kind": "scheduled"},
        },
    ]
    for payload in payloads:
        response = await client.post(f"{BASE_URL}/push/send", json=payload)
        response.raise_for_status()
        print("push:", response.json()["data"])


async def main() -> None:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await ensure_package(
                client,
                {
                    "app_name": "Orbiter Demo Android",
                    "package_name": "com.orbiter.demo",
                    "platform": "android",
                    "fcm_project_id": "demo-firebase-project",
                    "fcm_service_account_json": '{"type":"service_account","project_id":"demo-firebase-project","private_key_id":"demo-key-id","private_key":"-----BEGIN PRIVATE KEY-----\\nREPLACE_ME\\n-----END PRIVATE KEY-----\\n","client_email":"firebase-adminsdk@demo-firebase-project.iam.gserviceaccount.com","token_uri":"https://oauth2.googleapis.com/token"}',
                    "is_enable": True,
                },
            )
            await ensure_package(
                client,
                {
                    "app_name": "Orbiter Demo iOS",
                    "package_name": "com.orbiter.demo",
                    "platform": "ios",
                    "apns_key_id": "demo-key-id",
                    "apns_team_id": "demo-team-id",
                    "apns_cert_path": "/tmp/demo-apns.p8",
                    "apns_bundle_id": "com.orbiter.demo",
                    "apns_auth_key": "-----BEGIN PRIVATE KEY-----\nREPLACE_ME\n-----END PRIVATE KEY-----",
                    "apns_use_sandbox": True,
                    "is_enable": True,
                },
            )
            await send_demo_pushes(client)
    except httpx.ConnectError as exc:
        raise SystemExit(
            "无法连接到本地服务。\n"
            f"当前 BASE_URL: {BASE_URL}\n"
            "请先确认以下步骤已完成：\n"
            "1. 本地 PostgreSQL 可用，且已执行 alembic upgrade head\n"
            "2. 另一个终端正在运行 uvicorn app.main:app --reload\n"
            "3. 如果服务端口不是 8000，请用 BASE_URL 环境变量覆盖，例如：\n"
            "   BASE_URL=http://127.0.0.1:9000/api/v1 uv run python scripts/seed_demo.py"
        ) from exc


if __name__ == "__main__":
    asyncio.run(main())
