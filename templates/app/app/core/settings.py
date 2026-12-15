from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env_kind: str = "dev"
    database_url: str = "sqlite+aiosqlite:///./dev.db"
    api_title: str = "Example API"
    log_level: str = "INFO"
    llm_enabled: bool = False
    openai_api_key: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
