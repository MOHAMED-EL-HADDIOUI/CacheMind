from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    app_name: str = "GuardRailX"
    app_version: str = "1.0.0"
    debug: bool = False
    cors_allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    secret_key: str = "change-me-in-production"

    # ── LLM Provider ─────────────────────────────────────────────────
    llm_provider: str = "mock"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_default_model: str = "gpt-4"

    # ── Security thresholds ──────────────────────────────────────────
    injection_threshold: float = 0.7
    jailbreak_threshold: float = 70.0
    pii_action: str = "mask"  # mask | block | warn | log

    # ── Storage ──────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    postgres_url: str = "postgresql+asyncpg://guardrailx:guardrailx@localhost:5432/guardrailx"

    # ── Auth ─────────────────────────────────────────────────────────
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    api_key_prefix: str = "grx_"

    # ── Rate limiting ────────────────────────────────────────────────
    rate_limit_per_minute: int = 60

    # ── Metrics ──────────────────────────────────────────────────────
    enable_metrics: bool = True


settings = Settings()
