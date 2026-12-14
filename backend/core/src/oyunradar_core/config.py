"""Ortam değişkenlerinden okunan uygulama ayarları.

Tüm değişkenler ``OYUNRADAR_`` önekiyle okunur, ör. ``OYUNRADAR_DATABASE_URL``.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OYUNRADAR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Environment = Environment.LOCAL
    database_url: str = Field(
        description="SQLAlchemy async URL, ör. postgresql+asyncpg://user:pass@host:5432/oyunradar",
    )
    redis_url: str = "redis://localhost:6379/0"
    db_pool_size: int = Field(default=10, ge=1, le=100)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_echo: bool = False
    log_level: str = "INFO"

    @field_validator("database_url")
    @classmethod
    def _require_asyncpg(cls, value: str) -> str:
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError("database_url 'postgresql+asyncpg://' ile başlamalı")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Süreç boyunca tek bir Settings örneği döndürür."""
    return Settings()  # değerler ortam değişkenlerinden gelir
