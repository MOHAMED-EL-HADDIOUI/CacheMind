from __future__ import annotations

import secrets
from pydantic_settings import BaseSettings
from pydantic import model_validator


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    # ── App ───────────────────────────────────────────────────────────
    app_name: str = "CacheMind"
    app_version: str = "2.0.0"
    debug: bool = False
    cors_allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    # ── Auth ──────────────────────────────────────────────────────────
    # Admin credentials: must be set via environment variables in production.
    # Leave both empty to disable the default admin user.
    admin_username: str = ""
    admin_password: str = ""
    secret_key: str = ""  # REQUIRED: set via environment. Auto-generates only in debug mode.

    # ── Embeddings ────────────────────────────────────────────────────
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # ── Cache ─────────────────────────────────────────────────────────
    cache_backend: str = "redis"  # "redis" | "qdrant"
    cache_similarity_threshold: float = 0.87
    cache_ttl_seconds: int = 86400
    cache_lock_ttl_seconds: int = 30

    # ── Hybrid search weights ────────────────────────────────────────
    hybrid_vector_weight: float = 0.7
    hybrid_keyword_weight: float = 0.2
    hybrid_metadata_weight: float = 0.1

    # ── Redis ─────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    redis_key_prefix: str = "cachemind:"

    # ── Qdrant ────────────────────────────────────────────────────────
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "cachemind"

    # ── PostgreSQL (analytics) ───────────────────────────────────────
    postgres_url: str = "postgresql+asyncpg://cachemind:cachemind@localhost:5432/cachemind"
    postgres_sync_url: str = "postgresql://cachemind:cachemind@localhost:5432/cachemind"

    # ── LLM Provider ─────────────────────────────────────────────────
    llm_provider: str = "mock"  # "openai" | "anthropic" | "gemini" | "deepseek" | "ollama" | "mock"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_default_model: str = "gpt-4"
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    ollama_base_url: str = "http://localhost:11434"

    # ── Provider routing ─────────────────────────────────────────────
    routing_strategy: str = "cheapest"  # "cheapest" | "highest_quality" | "fallback"
    provider_fallback_order: list[str] = ["openai", "anthropic", "deepseek", "ollama"]

    # ── Metrics ───────────────────────────────────────────────────────
    enable_metrics: bool = True
    metrics_port: int = 9090

    # ── Observability ─────────────────────────────────────────────────
    enable_tracing: bool = False
    jaeger_endpoint: str = "http://localhost:14268/api/traces"

    # ── Security ──────────────────────────────────────────────────────
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    api_key_prefix: str = "cm_"

    # ── Cost estimation ──────────────────────────────────────────────
    cost_per_1k_tokens: dict[str, float] = {
        "gpt-4": 0.03,
        "gpt-4o": 0.005,
        "gpt-4o-mini": 0.00015,
        "gpt-3.5-turbo": 0.0005,
        "claude-3-opus": 0.015,
        "claude-3-sonnet": 0.003,
        "claude-3-haiku": 0.00025,
        "deepseek-chat": 0.00014,
        "deepseek-coder": 0.00014,
        "gemini-pro": 0.0005,
    }

    @model_validator(mode="after")
    def _validate_secret_key(self) -> "Settings":
        if not self.secret_key:
            if self.debug:
                self.secret_key = secrets.token_hex(32)
            else:
                raise ValueError(
                    "SECRET_KEY environment variable must be set in production. "
                    "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
                )
        if len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long.")
        return self


settings = Settings()
