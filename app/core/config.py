from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="Orbiter Push Service", alias="APP_NAME")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    app_env: str = Field(default="dev", alias="APP_ENV")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")

    db_mode: str = Field(default="postgres", alias="DB_MODE")
    database_url: str = Field(
        default="postgresql+asyncpg://orbiter:orbiter@127.0.0.1:5432/orbiter",
        alias="DATABASE_URL",
    )

    redis_enable: bool = Field(default=False, alias="REDIS_ENABLE")
    redis_url: str = Field(default="redis://127.0.0.1:6379/0", alias="REDIS_URL")

    push_max_schedule_day: int = Field(default=7, alias="PUSH_MAX_SCHEDULE_DAY")
    push_data_save_day: int = Field(default=90, alias="PUSH_DATA_SAVE_DAY")
    board_snapshot_interval: int = Field(default=3600, alias="BOARD_SNAPSHOT_INTERVAL")
    push_channel_mode: str = Field(default="mock", alias="PUSH_CHANNEL_MODE")
    llm_enable: bool = Field(default=True, alias="LLM_ENABLE")
    llm_provider_mode: str = Field(default="mock", alias="LLM_PROVIDER_MODE")
    llm_base_url: str = Field(default="https://api.openai.com/v1", alias="LLM_BASE_URL")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    llm_default_model: str = Field(default="gpt-4o-mini", alias="LLM_DEFAULT_MODEL")
    bailian_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        alias="BAILIAN_BASE_URL",
    )
    bailian_api_key: str | None = Field(default=None, alias="BAILIAN_API_KEY")
    bailian_default_model: str = Field(default="qwen-plus", alias="BAILIAN_DEFAULT_MODEL")
    llm_timeout_seconds: int = Field(default=60, alias="LLM_TIMEOUT_SECONDS")
    llm_healthcheck_enabled: bool = Field(default=False, alias="LLM_HEALTHCHECK_ENABLED")
    content_safety_enable: bool = Field(default=True, alias="CONTENT_SAFETY_ENABLE")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
