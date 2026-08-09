from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    app_name: str = "EvalForge"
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

    # ── Auth ─────────────────────────────────────────────────────────
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    api_key_prefix: str = "ef_"

    # ── Metrics ──────────────────────────────────────────────────────
    enable_metrics: bool = True

    # ── Storage ──────────────────────────────────────────────────────
    results_dir: str = "results"


settings = Settings()
