from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import PlatformType


class AppPackageConfigBase(BaseModel):
    app_name: str | None = Field(default=None, max_length=64)
    package_name: str = Field(..., max_length=128)
    platform: PlatformType
    fcm_key: str | None = None
    fcm_project_id: str | None = None
    fcm_service_account_json: str | None = None
    apns_key_id: str | None = None
    apns_team_id: str | None = None
    apns_cert_path: str | None = None
    apns_bundle_id: str | None = None
    apns_auth_key: str | None = None
    apns_use_sandbox: bool = False
    harmony_app_id: str | None = None
    harmony_client_id: str | None = None
    harmony_client_secret: str | None = None
    harmony_token_url: str | None = None
    harmony_push_url: str | None = None
    is_enable: bool = True
    llm_enable: bool = False


class AppPackageConfigCreate(AppPackageConfigBase):
    pass


class AppPackageConfigUpdate(BaseModel):
    id: int
    app_name: str | None = Field(default=None, max_length=64)
    fcm_key: str | None = None
    fcm_project_id: str | None = None
    fcm_service_account_json: str | None = None
    apns_key_id: str | None = None
    apns_team_id: str | None = None
    apns_cert_path: str | None = None
    apns_bundle_id: str | None = None
    apns_auth_key: str | None = None
    apns_use_sandbox: bool | None = None
    harmony_app_id: str | None = None
    harmony_client_id: str | None = None
    harmony_client_secret: str | None = None
    harmony_token_url: str | None = None
    harmony_push_url: str | None = None
    is_enable: bool | None = None
    llm_enable: bool | None = None


class AppPackageConfigDelete(BaseModel):
    id: int


class AppPackageConfigItem(AppPackageConfigBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    create_time: datetime
    update_time: datetime
