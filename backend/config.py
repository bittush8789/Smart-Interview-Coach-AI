"""
Application configuration with environment variable management.
Uses pydantic-settings for type-safe, validated configuration.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import Optional
from functools import lru_cache
import secrets


class Settings(BaseSettings):
    """
    Centralized configuration for Smart Interview Coach AI.
    All sensitive values are loaded from environment variables.
    """

    # ── App Settings ──────────────────────────────────────────────
    APP_NAME: str = "Smart Interview Coach AI"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"  # development | staging | production
    API_PREFIX: str = "/api"

    # ── Security ──────────────────────────────────────────────────
    SECRET_KEY: str = Field(
        default_factory=lambda: secrets.token_urlsafe(64),
        description="Secret key for signing — MUST be set in production",
    )
    ALLOWED_ORIGINS: list[str] = ["http://localhost:8000", "http://127.0.0.1:8000"]
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    # ── Rate Limiting ─────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 30
    RATE_LIMIT_BURST: int = 10

    # ── Database ──────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite:///./data/smart_interview.db"

    # ── AI Provider Keys ──────────────────────────────────────────
    GROQ_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None

    # ── LLM Settings ──────────────────────────────────────────────
    PRIMARY_PROVIDER: str = "groq"  # groq | google | openai
    FALLBACK_PROVIDERS: list[str] = ["google", "openai"]
    DEFAULT_TEMPERATURE: float = 0.7
    MAX_TOKENS: int = 2048
    REQUEST_TIMEOUT: int = 30

    # ── LLM Model Names ──────────────────────────────────────────
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    GOOGLE_MODEL: str = "gemini-2.0-flash"
    OPENAI_MODEL: str = "gpt-4o-mini"

    # ── Caching ───────────────────────────────────────────────────
    ENABLE_LLM_CACHE: bool = True
    CACHE_TTL_SECONDS: int = 3600
    CACHE_MAX_SIZE: int = 500

    # ── Observability ─────────────────────────────────────────────
    ENABLE_METRICS: bool = True
    ENABLE_TRACING: bool = True

    # ── Interview Settings ────────────────────────────────────────
    INTERVIEW_TOTAL_STEPS: int = 5
    MAX_ANSWER_LENGTH: int = 5000

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}")
        return v

    @field_validator("PRIMARY_PROVIDER")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        allowed = {"groq", "google", "openai"}
        if v not in allowed:
            raise ValueError(f"PRIMARY_PROVIDER must be one of {allowed}")
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )


@lru_cache()
def get_settings() -> Settings:
    """
    Cached settings singleton — avoids re-reading .env on every request.
    """
    return Settings()


# Convenience alias for backward compatibility
settings = get_settings()
