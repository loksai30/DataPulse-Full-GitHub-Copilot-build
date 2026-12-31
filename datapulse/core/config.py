from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://datapulse:datapulse@localhost:5432/datapulse"
    api_key: str = "development-only-change-me"
    encryption_key: str = ""
    demo_database_url: str = "postgresql://demo_admin:demo-admin-only@localhost:5433/shop"
    demo_mode: bool = True
    log_level: str = "INFO"
    profile_timeout_ms: int = 10_000
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
