from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: str = Field(
        default="postgresql+psycopg://careflow:careflow@localhost:5432/careflow"
    )
    askeva_api_enabled: bool = False
    askeva_webhook_enabled: bool = False
    askeva_api_base_url: str = ""
    askeva_auth_header: str = ""
    askeva_auth_value: str = ""
    askeva_send_endpoint: str = ""
    askeva_contacts_endpoint: str = ""
    askeva_leads_endpoint: str = ""
    askeva_verify_token: str = ""
    askeva_webhook_secret: str = ""
    daily_send_cap: int = 250
    kill_switch: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
