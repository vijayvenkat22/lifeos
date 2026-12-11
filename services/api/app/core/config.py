from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "LifeOS API"
    # Safe default: a deployment that forgets APP_ENV behaves like production
    app_env: Literal["local", "dev", "staging", "prod"] = "prod"
    db_host: str = "127.0.0.1"
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = "lifeos"
    db_user: str = "lifeos"
    db_password: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
