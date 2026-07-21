from __future__ import annotations

import anyio
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from prometheus_client import generate_latest

from app.analytics import analytics_store
from app.auth import auth_manager
from app.cache.semantic import SemanticCache
from app.config import settings
from app.llm.base import BaseLLMProvider
from app.metrics.prometheus import metrics
from app.models.schemas import (
    APIKeyCreate,
    APIKeyCreated,
    APIKeyResponse,
    BenchmarkResult,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    ClearCacheResponse,
    LoginRequest,
    QualityReport,
    TokenResponse,
)
from app.quality import quality_evaluator
from app.tenancy import tenant_manager
from app.api.budget_routes import router as budget_router
from starlette.responses import StreamingResponse

router = APIRouter(prefix="/v1", tags=["api"])
security = HTTPBearer(auto_error=False)

# Include budget router
router.include_router(budget_router)

cache: SemanticCache | None = None
llm_provider: BaseLLMProvider | None = None


def init_routes(semantic_cache: SemanticCache, provider: BaseLLMProvider) -> None:
    global cache, llm_provider
    cache = semantic_cache
    llm_provider = provider


# ── Auth dependency ───────────────────────────────────────────────────


async def require_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing authorization")

    token = credentials.credentials

    # Try API key first
    if token.startswith(settings.api_key_prefix):
        key_info = await auth_manager.verify_api_key(token)
        if key_info:
            return {"type": "api_key", "key_id": key_info["id"], "scopes": key_info["scopes"]}
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Try JWT
    payload = await auth_manager.verify_token(token)
    if payload:
        return {"type": "jwt", "user": payload.get("sub")}

    raise HTTPException(status_code=401, detail="Invalid token")


# ── Auth endpoints ────────────────────────────────────────────────────

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest) -> TokenResponse:
    if not await auth_manager.authenticate_user(req.username, req.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    result = auth_manager.create_token(req.username)
    return TokenResponse(**result)


@auth_router.post("/api-keys", response_model=APIKeyCreated)
async def create_api_key(req: APIKeyCreate, auth: dict = Depends(require_auth)) -> APIKeyCreated:
    result = await auth_manager.create_api_key(req.name, req.scopes, req.expires_in_days)
    return APIKeyCreated(**result)


@auth_router.get("/api-keys", response_model=list[APIKeyResponse])
async def list_api_keys(auth: dict = Depends(require_auth)) -> list[dict]:
    return await auth_manager.list_api_keys()


@auth_router.delete("/api-keys/{key_id}")
async def revoke_api_key(key_id: str, auth: dict = Depends(require_auth)) -> dict:
    success = await auth_manager.revoke_api_key(key_id)
    if not success:
        raise HTTPException(status_code=404, detail="API key not found")
    return {"revoked": True, "key_id": key_id}


# ── Chat endpoint ─────────────────────────────────────────────────────


@router.post("/chat/completions", response_model=None)
async def chat_completions(request: ChatCompletionRequest, auth: dict = Depends(require_auth)) -> Any:
    if cache is None or llm_provider is None:
        raise HTTPException(status_code=503, detail="CacheMind not initialised")

    from app.middleware.llm_proxy import LLMProxy

    proxy = LLMProxy(cache, llm_provider)
    return await proxy.handle(request)


# ── Cache management ─────────────────────────────────────────────────


@router.get("/cache/stats")
async def cache_stats(namespace: str | None = None) -> dict:
    if cache is None:
        raise HTTPException(status_code=503, detail="CacheMind not initialised")
    total = await cache.count(namespace)
    return {
        "total_entries": total,
        "hit_rate": round(metrics.hit_rate, 1),
        "tokens_saved": metrics.tokens_saved,
        "estimated_saved_usd": round(metrics.estimated_saved_usd(), 4),
    }


@router.delete("/cache/{entry_id}")
async def delete_cache_entry(entry_id: str) -> dict:
    if cache is None:
        raise HTTPException(status_code=503, detail="CacheMind not initialised")
    removed = await cache.invalidate(entry_id)
    return {"removed": removed, "entry_id": entry_id}


@router.post("/cache/clear", response_model=ClearCacheResponse)
async def clear_cache(namespace: str | None = None) -> ClearCacheResponse:
    if cache is None:
        raise HTTPException(status_code=503, detail="CacheMind not initialised")
    if namespace:
        count = await cache.invalidate_by_namespace(namespace)
    else:
        count = await cache.clear()
    return ClearCacheResponse(message="Cache cleared", entries_removed=count)


@router.post("/cache/invalidate/model")
async def invalidate_by_model(model: str) -> dict:
    if cache is None:
        raise HTTPException(status_code=503, detail="CacheMind not initialised")
    count = await cache.invalidate_by_model(model)
    return {"removed": count, "model": model}


@router.post("/cache/cleanup")
async def cleanup_expired() -> dict:
    if cache is None:
        raise HTTPException(status_code=503, detail="CacheMind not initialised")
    count = await cache.cleanup_expired()
    return {"removed": count}


# ── Tenancy ───────────────────────────────────────────────────────────


@router.post("/tenants")
async def create_tenant(name: str) -> dict:
    tenant = tenant_manager.create_tenant(name)
    return tenant.model_dump()


@router.get("/tenants")
async def list_tenants() -> list[dict]:
    return [t.model_dump() for t in tenant_manager.list_tenants()]


# ── Analytics ─────────────────────────────────────────────────────────


@router.get("/analytics/summary")
async def analytics_summary(model: str | None = None) -> dict:
    return await analytics_store.get_summary(model=model)


@router.get("/analytics/logs")
async def analytics_logs(limit: int = 100) -> list[dict]:
    return await analytics_store.get_recent_logs(limit)


# ── Quality ───────────────────────────────────────────────────────────


@router.get("/quality/report", response_model=QualityReport)
async def quality_report() -> QualityReport:
    return quality_evaluator.get_report(settings.cache_similarity_threshold)


@router.post("/quality/evaluate")
async def quality_evaluate(prompt: str, similarity: float, was_hit: bool, correct: bool) -> dict:
    quality_evaluator.record_evaluation(prompt, similarity, was_hit, correct)
    return {"recorded": True}


# ── Benchmark ────────────────────────────────────────────────────────


@router.post("/benchmark")
async def run_benchmark() -> BenchmarkResult:
    if cache is None:
        raise HTTPException(status_code=503, detail="CacheMind not initialised")

    test_prompts = [
        "What is RAG?",
        "Explain retrieval augmented generation",
        "How does caching work in LLMs?",
        "Tell me about vector databases",
        "What are transformers in deep learning?",
        "How do attention mechanisms work?",
        "Explain Kubernetes architecture",
        "Describe how Kubernetes works internally",
        "What is Docker?",
        "How does containerization work?",
        "What is machine learning?",
        "Explain supervised learning",
        "What is reinforcement learning?",
        "How do neural networks learn?",
        "What is gradient descent?",
    ]

    llm_calls = 0
    cache_hits_count = 0
    total = len(test_prompts)

    for prompt in test_prompts:
        result = await cache.get(prompt)
        if result is not None:
            cache_hits_count += 1
        else:
            llm_calls += 1
            text = await llm_provider.generate(
                messages=[ChatMessage(role="user", content=prompt)],
                model=settings.openai_default_model,
            )
            await cache.set(prompt, text, model=settings.openai_default_model)

    hit_rate = (cache_hits_count / total * 100) if total else 0
    avoided = total - llm_calls

    tokens_per_call = 150
    cost_per_1k = settings.cost_per_1k_tokens.get(settings.openai_default_model, 0.03)
    total_cost_without = total * tokens_per_call / 1000 * cost_per_1k
    total_cost_with = llm_calls * tokens_per_call / 1000 * cost_per_1k
    savings = total_cost_without - total_cost_with

    return BenchmarkResult(
        total_requests=total,
        hit_rate=round(hit_rate, 1),
        llm_calls=llm_calls,
        cache_hits=cache_hits_count,
        llm_calls_avoided=avoided,
        estimated_cost_reduction_pct=round(hit_rate, 1),
        estimated_savings_usd=round(savings, 4),
    )


# ── Prometheus metrics ───────────────────────────────────────────────


@router.get("/metrics")
async def prometheus_metrics() -> str:
    return generate_latest().decode()
