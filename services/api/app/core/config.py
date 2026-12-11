from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "LifeOS API"
    # Safe default: a deployment that forgets APP_ENV behaves like production
    app_env: Literal["local", "dev", "staging", "prod"] = "prod"


@lru_cache
def get_settings() -> Settings:
    return Settings()