# Orbiter Push Service

基于 FastAPI 的轻量级多应用推送服务，支持：

- 多包名独立配置与白名单校验
- 即时推送、延时推送、定点推送
- 推送任务记录、明细查询、统计概览
- PostgreSQL 持久化存储

## 快速启动

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
docker compose up -d postgres
alembic upgrade head
uvicorn app.main:app --reload
```

接口文档：

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## 关键接口

- `GET /api/v1/health`
- `POST /api/v1/admin/package/create`
- `GET /api/v1/admin/package/list`
- `POST /api/v1/push/send`
- `GET /api/v1/push/task/info`
- `POST /api/v1/push/task/cancel`
- `GET /api/v1/push/stat/overview`
- `GET /api/v1/push/record/list`
- `GET /api/v1/push/record/detail`

## 推送通道说明

当前仓库已实现统一推送适配层。为保证本地可运行和便于后续接入正式三方 SDK：

- 默认使用 `mock` 模式模拟 FCM / APNs / 鸿蒙推送成功
- 切换 `PUSH_CHANNEL_MODE=real` 后，会启用真实通道骨架
- FCM 已补 OAuth2 service account + HTTP v1 请求骨架
- APNs 已补 JWT 签名 + HTTP/2 推送骨架
- 鸿蒙已补 OAuth2 client credentials + 推送请求骨架
- 各平台凭证字段定义见 [app/schemas/package.py](/Users/Shared/workspace/GitHub/orbiter/app/schemas/package.py)

## 环境变量

请参考 `.env.example`。

## 本地 Demo

1. 启动 PostgreSQL：

```bash
docker compose up -d postgres
```

2. 启动服务：

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

3. 初始化一组 demo 数据：

```bash
python3 scripts/seed_demo.py
```

4. 用 [demo/demo.http](/Users/Shared/workspace/GitHub/orbiter/demo/demo.http) 里的请求直接验证接口。

## 数据库迁移

初始化或升级 PostgreSQL 表结构：

```bash
alembic upgrade head
```

创建新的迁移版本：

```bash
alembic revision -m "describe change"
```
