from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import init_routes, router as api_router, auth_router
from app.analytics import analytics_store
from app.auth import auth_manager
from app.config import settings
from app.dashboard.stats import router as dashboard_router
from app.embeddings.encoder import encoder
from app.llm.base import BaseLLMProvider
from app.cache.semantic import SemanticCache
from app.cache.redis_cache import RedisCache
from app.cache.qdrant_cache import QdrantCache
from app.router import router as provider_router, create_provider
from app.middleware.error_handling import (
    APIError,
    api_error_handler,
    http_exception_handler,
    validation_exception_handler,
    unhandled_exception_handler,
    request_id_middleware,
)
from app.middleware.budget_enforcement import BudgetEnforcementMiddleware
from app.observability import tracing, setup_logging, get_logger
from app.metrics.prometheus import metrics


# ── Singletons ───────────────────────────────────────────────────────

logger = setup_logging(level="DEBUG" if settings.debug else "INFO", service_name="cachemind")
semantic_cache = SemanticCache()
llm_provider: BaseLLMProvider | None = None

budget_service = BudgetService()


def _create_backend():
    if settings.cache_backend == "qdrant":
        return QdrantCache()
    return RedisCache()


# ── Lifecycle ────────────────────────────────────────────────────────


async def _cleanup_worker():
    while True:
        await asyncio.sleep(300)
        removed = await semantic_cache.cleanup_expired()
        if removed > 0:
            logger.info("cache_cleanup", extra={"entries_removed": removed})


async def _startup() -> None:
    global llm_provider

    # Pre-load embedding model so first request is fast
    encoder.ensure_initialized()

    # Connect auth manager to Redis
    await auth_manager.connect()
    await analytics_store.connect()
    # Ensure default admin user exists
    if settings.admin_username and settings.admin_password:
        try:
            if not await auth_manager.authenticate_user(settings.admin_username, settings.admin_password):
                await auth_manager.create_user(settings.admin_username, settings.admin_password, role="admin")
        except Exception:
            await auth_manager.create_user(settings.admin_username, settings.admin_password, role="admin")

    # Observability
    if settings.enable_tracing:
        tracing.setup(service_name="cachemind", enable_console=settings.debug)

    # Budget service
    await budget_service.connect()

    # Cache backend
    backend = _create_backend()
    await backend.connect()
    semantic_cache.set_backend(backend)

    # LLM provider with routing
    llm_provider = create_provider(settings.llm_provider)
    provider_router.register(settings.llm_provider, llm_provider)

    # Register fallback providers
    for name in settings.provider_fallback_order:
        if name != settings.llm_provider:
            try:
                p = create_provider(name)
                provider_router.register(name, p)
            except Exception:
                pass

    init_routes(semantic_cache, llm_provider)

    logger.info(
        "startup_complete",
        extra={
            "version": settings.app_version,
            "backend": settings.cache_backend,
            "provider": settings.llm_provider,
            "routing": settings.routing_strategy,
            "threshold": settings.cache_similarity_threshold,
        },
    )


async def _shutdown() -> None:
    if llm_provider:
        await llm_provider.close()
    if semantic_cache._backend:
        await semantic_cache._backend.disconnect()
    await budget_service.disconnect()
    await auth_manager.disconnect()
    await analytics_store.disconnect()
    tracing.shutdown()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await _startup()
    task = asyncio.create_task(_cleanup_worker())
    try:
        yield
    finally:
        task.cancel()
        await _shutdown()


# ── App ──────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.app_name,
    description="Enterprise semantic caching and cost optimization platform for LLM applications",
    version=settings.app_version,
    lifespan=lifespan,
)

# ── Error handling ────────────────────────────────────────────────────
app.add_exception_handler(APIError, api_error_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exceptions import RequestValidationError

app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)

# ── Middleware ─────────────────────────────────────────────────────────
app.middleware("http")(request_id_middleware)
app.add_middleware(BudgetEnforcementMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(auth_router)
app.include_router(dashboard_router)


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "backend": settings.cache_backend,
        "provider": settings.llm_provider,
        "routing": settings.routing_strategy,
        "docs": "/docs",
        "dashboard": "/dashboard",
    }


@app.get("/health")
async def health():
    return {"status": "ok", "version": settings.app_version}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.debug)
