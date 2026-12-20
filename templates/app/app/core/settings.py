from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env_kind: str = "dev"
    database_url: str = Field(default="sqlite+aiosqlite:///./dev.db")

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_postgres_driver(cls, value: object) -> object:
        if not isinstance(value, str) or "://" not in value:
            return value
        if value.startswith("postgresql+asyncpg://"):
            return value
        scheme, _, rest = value.partition("://")
        # Bare postgresql:// → psycopg in SQLAlchemy 2; explicit +psycopg needs the package.
        if scheme in ("postgresql", "postgres") or scheme.startswith("postgresql+psycopg"):
            return f"postgresql+asyncpg://{rest}"
        return value

    api_title: str = "Example API"
    cookie_secure: bool = False  # True in production (HTTPS)
    # Ordered Fernet keys for TOTP seed at rest (first encrypts). See ADR-0003 / ADR-0004.
    fernet_keys: list[SecretStr] = Field(default_factory=lambda: list[SecretStr]())
    totp_issuer: str = "Moneykeeper"
    log_level: str = "INFO"
    llm_enabled: bool = False
    openai_api_key: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
