"""
config.py — Application Configuration with pydantic-settings

Production-ready configuration management.
All configuration comes from environment variables or a .env file.
Validation runs at startup — the app crashes immediately with a clear
error if required configuration is missing or invalid.

Install: pip install pydantic-settings
Usage:   from app.core.config import settings
"""

from __future__ import annotations

import os
import secrets
from functools import lru_cache
from typing import Literal

from pydantic import (
    AnyHttpUrl,
    EmailStr,
    Field,
    PostgresDsn,
    RedisDsn,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    pydantic-settings reads values from:
    1. Environment variables (highest priority)
    2. .env file
    3. .env.{ENVIRONMENT} file (if ENVIRONMENT is set)
    4. Default values defined here (lowest priority)

    All required fields (no default) must be provided via env or .env file.
    The application will fail at startup with a clear validation error if any
    required field is missing or if a value fails validation.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,    # DATABASE_URL == database_url
        extra="ignore",          # Ignore unknown env vars (CI/CD often adds extras)
        validate_default=True,   # Also validate default values
    )

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------

    APP_NAME: str = Field(default="MyApp API", description="Application display name.")
    APP_VERSION: str = Field(default="1.0.0", description="Current application version (SemVer).")
    ENVIRONMENT: Literal["development", "staging", "production"] = Field(
        default="production",
        description="Deployment environment. Controls behaviour like debug mode and CORS.",
    )
    DEBUG: bool = Field(
        default=False,
        description="Enable debug mode. Never True in production.",
    )
    API_PREFIX: str = Field(
        default="/api/v1",
        description="Global API route prefix.",
    )

    # ------------------------------------------------------------------
    # Security
    # ------------------------------------------------------------------

    SECRET_KEY: str = Field(
        ...,  # Required — no default
        min_length=32,
        description=(
            "Cryptographically random secret key for JWT signing and other HMAC operations. "
            "Generate with: python -c \"import secrets; print(secrets.token_hex(32))\""
        ),
    )
    JWT_ALGORITHM: str = Field(
        default="HS256",
        description="JWT signing algorithm.",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        ge=5,
        le=1440,  # Max 24 hours
        description="Access token lifetime in minutes.",
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        ge=1,
        le=90,
        description="Refresh token lifetime in days.",
    )
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="CORS allowed origins. In production, must be explicit URLs (no wildcards).",
    )
    ALLOWED_HOSTS: list[str] = Field(
        default=["*"],
        description="Allowed Host header values. Restrict in production.",
    )

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------

    DATABASE_URL: str = Field(
        ...,  # Required
        description=(
            "PostgreSQL async connection URL. "
            "Format: postgresql+asyncpg://user:password@host:port/dbname"
        ),
    )
    DB_POOL_SIZE: int = Field(
        default=10,
        ge=1,
        le=50,
        description="SQLAlchemy connection pool size per worker process.",
    )
    DB_MAX_OVERFLOW: int = Field(
        default=20,
        ge=0,
        le=100,
        description="Max connections above pool_size that can be created transiently.",
    )
    DB_POOL_TIMEOUT: int = Field(
        default=30,
        ge=5,
        description="Seconds to wait for a pool connection before raising an error.",
    )
    DB_ECHO: bool = Field(
        default=False,
        description="Log all SQL statements. For development debugging only.",
    )

    # ------------------------------------------------------------------
    # Redis
    # ------------------------------------------------------------------

    REDIS_URL: str = Field(
        default="redis://localhost:6379",
        description="Redis connection URL for caching and rate limiting.",
    )
    CELERY_BROKER_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Message broker URL for Celery workers.",
    )
    CELERY_RESULT_BACKEND: str = Field(
        default="redis://localhost:6379/1",
        description="Result backend URL for Celery task results.",
    )

    # ------------------------------------------------------------------
    # File Storage
    # ------------------------------------------------------------------

    STORAGE_BACKEND: Literal["s3", "azure", "local"] = Field(
        default="local",
        description="File storage backend. 'local' is for development only.",
    )
    # AWS S3 / S3-compatible
    AWS_ACCESS_KEY_ID: str | None = Field(
        default=None,
        description="AWS access key. Required when STORAGE_BACKEND='s3'.",
    )
    AWS_SECRET_ACCESS_KEY: str | None = Field(
        default=None,
        description="AWS secret key. Required when STORAGE_BACKEND='s3'.",
    )
    AWS_REGION: str = Field(
        default="us-east-1",
        description="AWS region for S3 operations.",
    )
    S3_BUCKET: str | None = Field(
        default=None,
        description="S3 bucket name. Required when STORAGE_BACKEND='s3'.",
    )
    S3_ENDPOINT_URL: str | None = Field(
        default=None,
        description="S3-compatible endpoint URL. Set for MinIO/Cloudflare R2. Leave None for AWS.",
    )
    # Azure Blob
    AZURE_STORAGE_CONNECTION_STRING: str | None = Field(
        default=None,
        description="Azure Storage connection string. Required when STORAGE_BACKEND='azure'.",
    )
    AZURE_BLOB_CONTAINER: str = Field(
        default="uploads",
        description="Azure Blob container name.",
    )

    # ------------------------------------------------------------------
    # Email
    # ------------------------------------------------------------------

    SENDGRID_API_KEY: str | None = Field(
        default=None,
        description="SendGrid API key for transactional email.",
    )
    EMAIL_FROM: str = Field(
        default="noreply@myapp.com",
        description="Default From address for outgoing emails.",
    )
    EMAIL_FROM_NAME: str = Field(
        default="MyApp",
        description="Display name for outgoing emails.",
    )

    # ------------------------------------------------------------------
    # Rate Limiting
    # ------------------------------------------------------------------

    RATE_LIMIT_ENABLED: bool = Field(
        default=True,
        description="Enable rate limiting. Disable in test environments.",
    )
    RATE_LIMIT_DEFAULT: str = Field(
        default="100/minute",
        description="Default rate limit for all endpoints.",
    )
    RATE_LIMIT_AUTH: str = Field(
        default="5/minute",
        description="Rate limit for authentication endpoints (login, password reset).",
    )

    # ------------------------------------------------------------------
    # Observability
    # ------------------------------------------------------------------

    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Application log level.",
    )
    SENTRY_DSN: str | None = Field(
        default=None,
        description="Sentry DSN for error tracking. Leave None to disable.",
    )
    OTEL_EXPORTER_OTLP_ENDPOINT: str | None = Field(
        default=None,
        description="OpenTelemetry collector endpoint for distributed tracing.",
    )

    # ------------------------------------------------------------------
    # Feature Flags
    # ------------------------------------------------------------------

    FEATURE_EMAIL_VERIFICATION: bool = Field(
        default=True,
        description="Require email verification after registration.",
    )
    FEATURE_MULTI_TENANCY: bool = Field(
        default=False,
        description="Enable multi-tenant mode with tenant isolation.",
    )
    FEATURE_WEBSOCKETS: bool = Field(
        default=True,
        description="Enable WebSocket endpoints.",
    )

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if v == "changeme" or v == "development-secret-key":
            raise ValueError(
                "SECRET_KEY must be a real random value. "
                "Generate with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        return v

    @field_validator("ALLOWED_ORIGINS")
    @classmethod
    def validate_origins_in_production(cls, v: list[str], info: object) -> list[str]:
        # Note: In a real validator, you would check the ENVIRONMENT value.
        # Simplified here for clarity.
        return v

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not (v.startswith("postgresql") or v.startswith("sqlite")):
            raise ValueError(
                "DATABASE_URL must be a PostgreSQL or SQLite URL. "
                "Example: postgresql+asyncpg://user:pass@localhost:5432/mydb"
            )
        return v

    @model_validator(mode="after")
    def validate_s3_config(self) -> "Settings":
        """Validate that S3 credentials are provided when S3 backend is selected."""
        if self.STORAGE_BACKEND == "s3":
            missing = []
            if not self.AWS_ACCESS_KEY_ID:
                missing.append("AWS_ACCESS_KEY_ID")
            if not self.AWS_SECRET_ACCESS_KEY:
                missing.append("AWS_SECRET_ACCESS_KEY")
            if not self.S3_BUCKET:
                missing.append("S3_BUCKET")
            if missing:
                raise ValueError(
                    f"STORAGE_BACKEND='s3' requires: {', '.join(missing)}"
                )
        elif self.STORAGE_BACKEND == "azure":
            if not self.AZURE_STORAGE_CONNECTION_STRING:
                raise ValueError(
                    "STORAGE_BACKEND='azure' requires AZURE_STORAGE_CONNECTION_STRING"
                )
        return self

    @model_validator(mode="after")
    def validate_debug_not_in_production(self) -> "Settings":
        if self.ENVIRONMENT == "production" and self.DEBUG:
            raise ValueError("DEBUG must be False in production environment")
        return self

    # ------------------------------------------------------------------
    # Computed properties
    # ------------------------------------------------------------------

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def docs_url(self) -> str | None:
        """Swagger UI available in development and staging only."""
        return "/docs" if not self.is_production else None

    @property
    def redoc_url(self) -> str | None:
        """ReDoc available in development and staging only."""
        return "/redoc" if not self.is_production else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached Settings instance.

    Using lru_cache ensures the .env file is read and validated only once,
    and the same object is returned on every import.

    In tests, clear the cache to load different settings:
        get_settings.cache_clear()
    """
    return Settings()


# Convenience singleton — import this in all modules
settings: Settings = get_settings()
