# Orbiter Push Service

基于 FastAPI 的轻量级多应用推送服务，支持：

- 多包名独立配置与白名单校验
- 即时推送、延时推送、定点推送
- 推送任务记录、明细查询、统计概览
- PostgreSQL 持久化存储

## Python 与依赖管理

- Python 版本使用 `uv` 管理，当前要求 `Python 3.11+`
- 项目依赖使用 `requirements.txt` 管理
- `pyproject.toml` 仅保留项目元数据，并动态读取 `requirements.txt` 作为依赖来源

## 快速启动

```bash
uv python install 3.11
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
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
- `POST /api/v1/admin/llm/api-key/create`
- `GET /api/v1/admin/llm/prompt/list`
- `POST /api/v1/admin/llm/safety-rule/create`
- `POST /api/v1/push/send`
- `GET /api/v1/push/task/info`
- `POST /api/v1/push/task/cancel`
- `GET /api/v1/push/stat/overview`
- `GET /api/v1/push/record/list`
- `GET /api/v1/push/record/detail`
- `POST /api/v1/llm/generate`
- `GET /api/v1/llm/stat/overview`
- `GET /api/v1/llm/stat/by-package`
- `GET /api/v1/llm/stat/by-user`
- `GET /api/v1/llm/stat/by-model`
- `GET /api/v1/llm/stat/trend`

## 推送通道说明

当前仓库已实现统一推送适配层。为保证本地可运行和便于后续接入正式三方 SDK：

- 默认使用 `mock` 模式模拟 FCM / APNs / 鸿蒙推送成功
- 切换 `PUSH_CHANNEL_MODE=real` 后，会启用真实通道骨架
- FCM 已补 OAuth2 service account + HTTP v1 请求骨架
- APNs 已补 JWT 签名 + HTTP/2 推送骨架
- 鸿蒙已补 OAuth2 client credentials + 推送请求骨架
- 各平台凭证字段定义见 [app/schemas/package.py](/Users/Shared/MyRoot/GitHub/orbiter/app/schemas/package.py)

## 环境变量

请参考 `.env.example`。

默认数据库连接为：

```bash
DATABASE_URL=postgresql+asyncpg://orbiter:orbiter@127.0.0.1:5432/orbiter
```

如果你的本地 PostgreSQL 用户名、密码、端口或数据库名不同，请先修改 `.env` 中的 `DATABASE_URL`。

## 本地 Demo

1. 准备 Python 与依赖：

```bash
uv python install 3.11
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt
```

2. 准备本地 PostgreSQL：

```bash
createdb orbiter
```

如果你本地还没有对应账号，也可以先创建用户并授权：

```bash
createuser orbiter
psql -d postgres -c "ALTER USER orbiter WITH PASSWORD 'orbiter';"
psql -d postgres -c "GRANT ALL PRIVILEGES ON DATABASE orbiter TO orbiter;"
```

如果你已经有可用的本地 PostgreSQL 实例，只需要确保 `.env` 里的 `DATABASE_URL` 指向正确的库即可。

3. 初始化表结构并启动服务：

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

请保持这个服务进程在另一个终端里持续运行。

4. 初始化一组 demo 数据：

```bash
uv run python scripts/seed_demo.py
```

如果你的服务不是运行在 `127.0.0.1:8000`，可以覆盖脚本使用的地址：

```bash
BASE_URL=http://127.0.0.1:9000/api/v1 uv run python scripts/seed_demo.py
```

5. 用 [demo/demo.http](/Users/Shared/MyRoot/GitHub/orbiter/demo/demo.http) 里的请求直接验证接口。

## 数据库迁移

初始化或升级 PostgreSQL 表结构：

```bash
alembic upgrade head
```

创建新的迁移版本：

```bash
alembic revision -m "describe change"
```

## PostgreSQL 说明

- 默认使用你本地已有的 PostgreSQL 引擎，不依赖 Docker
- 默认连接地址见 `.env.example`，可按你的本地环境调整

## 大模型模块

- 仅允许已启用 `llm_enable=true` 的已有包名访问 LLM 功能
- 调用时通过 `X-API-Key` 自动识别应用、账号和设备身份
- `/api/v1/llm/generate` 对外只暴露提示词标识和输入文本
- 会记录完整输入、消息列表、提示词、模型输出、token 消耗和安全校验结果
- 支持按应用、用户、模型类型和天/周/月维度统计 token 消耗
- 支持提示词模板管理和内容安全规则管理
- `/api/v1/health` 已纳入数据库、LLM 模块和内容安全模块状态

### 推荐接入流程

1. 先在应用配置里把目标包名的 `llm_enable` 打开
2. 调用 `/api/v1/admin/llm/api-key/create` 生成临时 API Key
3. 调用 `/api/v1/admin/llm/prompt/create` 创建提示词模板
4. 按需调用 `/api/v1/admin/llm/safety-rule/create` 配置敏感词和违法内容规则
5. 使用 `X-API-Key` 请求 `/api/v1/llm/generate`

创建临时 `X-API-Key` 时，建议同时带上以下身份维度，便于审计和统计：

- `account_id`：账号标识
- `device_uuid`：手机或设备唯一标识
- `client_system`：客户端系统，例如 `android`、`ios`、`google_play`、`harmony`

`api_key` 直接使用 `package_name:account_id:device_uuid` 组合值，创建接口和列表接口都会返回完整值。
当前不再支持过期时间，key 生命周期仅由创建、启用和吊销控制。

创建提示词模板时，当前只需要传：

- `package_name`
- `prompt_name`
- `prompt_desc`
- `is_enable`
- `prompt_content`

`prompt_key` 由服务端自动生成 GUID，用于保证唯一性。
`prompt_desc` 是描述性字段，类似副标题，用于补充说明提示词用途和场景。

提示词模板表当前只保留最小必要字段，不再存储 `scene`、`model_name`、`model_type`、`system_prompt`。

### LLM 环境变量

```bash
LLM_ENABLE=true
LLM_PROVIDER_MODE=mock
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=
LLM_DEFAULT_MODEL=gpt-4o-mini
BAILIAN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
BAILIAN_API_KEY=
BAILIAN_DEFAULT_MODEL=qwen-plus
LLM_TIMEOUT_SECONDS=60
LLM_HEALTHCHECK_ENABLED=false
CONTENT_SAFETY_ENABLE=true
```

### 接入阿里百炼

当前代码已原生支持 `LLM_PROVIDER_MODE=aliyun_bailian`。

推荐配置：

```bash
LLM_PROVIDER_MODE=aliyun_bailian
BAILIAN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
BAILIAN_API_KEY=你的百炼_API_Key
BAILIAN_DEFAULT_MODEL=qwen-plus
```

常见地域示例：

- 北京：`https://dashscope.aliyuncs.com/compatible-mode/v1`
- 新加坡：`https://dashscope-intl.aliyuncs.com/compatible-mode/v1`
- 弗吉尼亚：`https://dashscope-us.aliyuncs.com/compatible-mode/v1`
- 中国香港：`https://cn-hongkong.dashscope.aliyuncs.com/compatible-mode/v1`

## 常用 uv 命令

```bash
# 查看 uv 管理的 Python
uv python list

# 安装/切换到指定 Python 版本
uv python install 3.11

# 在虚拟环境中执行脚本
uv run python scripts/seed_demo.py

# 新增依赖后，更新 requirements.txt 并重新安装
uv pip install -r requirements.txt
```
