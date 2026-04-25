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


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
