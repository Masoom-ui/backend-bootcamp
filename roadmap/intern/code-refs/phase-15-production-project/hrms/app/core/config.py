"""
Application configuration via pydantic-settings.

WHY pydantic-settings?
  - Type-safe configuration: misconfigured values are caught at startup, not runtime
  - Automatic environment variable loading (no manual os.getenv())
  - Secret masking: sensitive fields are not printed in repr()
  - Computed properties: derive complex values (database URL) from simple ones
  - Environment file support: .env files for local development

HOW IT WORKS:
  pydantic-settings reads environment variables case-insensitively.
  POSTGRES_HOST in the environment maps to postgres_host in the model.
  Values are validated and coerced to the declared Python type.
"""
from __future__ import annotations

from enum import Enum
from functools import lru_cache
from typing import Any

from pydantic import AnyHttpUrl, PostgresDsn, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    """Valid deployment environments."""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    All fields have sensible defaults for local development.
    Production-required fields are validated in the model_validator below.

    Fields annotated with SecretStr will not be printed in logs or repr().
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",           # Ignore unknown env vars (don't raise an error)
    )

    # ─── Application ──────────────────────────────────────────────────────────
    app_env: Environment = Environment.DEVELOPMENT
    app_name: str = "HRMS"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    secret_key: SecretStr = SecretStr("change-me-in-production-32-chars-minimum!")

    # ─── Database ─────────────────────────────────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "hrms"
    postgres_user: str = "hrms_user"
    postgres_password: SecretStr = SecretStr("hrms_password")
    database_pool_size: int = 20
    database_max_overflow: int = 0

    # ─── Redis ────────────────────────────────────────────────────────────────
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: SecretStr | None = None

    # ─── JWT ──────────────────────────────────────────────────────────────────
    jwt_secret_key: SecretStr = SecretStr("change-me-jwt-secret-key-32-chars!")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # ─── Security ─────────────────────────────────────────────────────────────
    allowed_hosts: list[str] = ["localhost", "127.0.0.1"]
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8080"]
    max_login_attempts: int = 5
    account_lockout_minutes: int = 30

    # ─── Email ────────────────────────────────────────────────────────────────
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    email_from: str = "noreply@hrms.local"
    email_from_name: str = "HRMS System"

    # ─── File Storage ─────────────────────────────────────────────────────────
    storage_backend: str = "local"       # "local" | "azure" | "s3"
    local_storage_path: str = "./uploads"
    max_upload_size_mb: int = 50

    # Azure Blob Storage (optional — only needed if storage_backend = "azure")
    azure_storage_account_name: str | None = None
    azure_storage_account_key: SecretStr | None = None
    azure_storage_container_name: str = "hrms-documents"

    # ─── Celery ───────────────────────────────────────────────────────────────
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_task_always_eager: bool = False   # Set True in tests

    # ─── Observability ────────────────────────────────────────────────────────
    sentry_dsn: str | None = None
    otel_endpoint: str | None = None
    prometheus_enabled: bool = True

    # ─── Computed Properties ──────────────────────────────────────────────────

    @property
    def database_url(self) -> str:
        """
        Construct the async PostgreSQL DSN.

        Using asyncpg driver for async SQLAlchemy.
        Format: postgresql+asyncpg://user:password@host:port/dbname
        """
        password = self.postgres_password.get_secret_value()
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def sync_database_url(self) -> str:
        """
        Synchronous database URL for Alembic migrations.

        Alembic runs synchronously, so we need the psycopg2 driver.
        """
        password = self.postgres_password.get_secret_value()
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def redis_url(self) -> str:
        """Construct the Redis connection URL."""
        if self.redis_password:
            password = self.redis_password.get_secret_value()
            return f"redis://:{password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def is_production(self) -> bool:
        return self.app_env == Environment.PRODUCTION

    @property
    def is_development(self) -> bool:
        return self.app_env == Environment.DEVELOPMENT

    @property
    def is_testing(self) -> bool:
        return self.app_env == Environment.TESTING

    # ─── Validators ───────────────────────────────────────────────────────────

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Ensure log level is one of the valid Python logging levels."""
        valid = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in valid:
            raise ValueError(f"log_level must be one of {valid}")
        return upper

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Any) -> list[str]:
        """
        Allow cors_origins to be a JSON string or a comma-separated string.

        In Docker environments, it's common to set list values as
        JSON strings: CORS_ORIGINS='["http://app.com", "http://api.com"]'
        """
        if isinstance(v, str):
            if v.startswith("["):
                import json
                return json.loads(v)
            return [origin.strip() for origin in v.split(",")]
        return v

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """
        Enforce that production-critical settings are not using defaults.

        This prevents accidentally deploying to production with test secrets.
        """
        if self.app_env == Environment.PRODUCTION:
            weak_secret = "change-me"
            if weak_secret in self.secret_key.get_secret_value():
                raise ValueError("SECRET_KEY must be changed in production")
            if weak_secret in self.jwt_secret_key.get_secret_value():
                raise ValueError("JWT_SECRET_KEY must be changed in production")
            if self.debug:
                raise ValueError("DEBUG must be False in production")
            if not self.sentry_dsn:
                # Warning, not an error — Sentry is optional but recommended
                import warnings
                warnings.warn("SENTRY_DSN not set in production", stacklevel=2)
        return self


# ─── Cached Settings Instance ──────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return the cached settings instance.

    @lru_cache ensures Settings() is only instantiated once per process.
    This means environment variables are read once at startup.

    In tests, clear the cache between tests:
        from app.core.config import get_settings
        get_settings.cache_clear()
    """
    return Settings()
