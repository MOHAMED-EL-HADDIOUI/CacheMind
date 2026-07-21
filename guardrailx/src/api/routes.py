from __future__ import annotations

import time
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from prometheus_client import generate_latest

from src.config import settings
from src.core.auth import auth_manager
from src.core.gateway import GuardRailGateway
from src.core.metrics import metrics
from src.models.schemas import (
    APIKeyCreate, APIKeyCreated, APIKeyResponse,
    ChatCompletionRequest, ChatCompletionResponse,
    LoginRequest, SecurityVerdict, TokenResponse,
)

router = APIRouter(prefix="/v1", tags=["api"])
auth_router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)

gateway: GuardRailGateway | None = None


def init_gateway(g: GuardRailGateway) -> None:
    global gateway
    gateway = g


async def require_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing authorization")
    token = credentials.credentials
    if token.startswith(settings.api_key_prefix):
        key_info = auth_manager.verify_api_key(token)
        if key_info:
            return {"type": "api_key", **key_info}
        raise HTTPException(status_code=401, detail="Invalid API key")
    payload = auth_manager.verify_token(token)
    if payload:
        return {"type": "jwt", "user": payload.get("sub")}
    raise HTTPException(status_code=401, detail="Invalid token")


# ── Auth ──────────────────────────────────────────────────────────────

@auth_router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest) -> TokenResponse:
    if not auth_manager.authenticate_user(req.username, req.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    result = auth_manager.create_token(req.username)
    return TokenResponse(**result)


@auth_router.post("/api-keys", response_model=APIKeyCreated)
async def create_api_key(req: APIKeyCreate, auth: dict = Depends(require_auth)) -> APIKeyCreated:
    return APIKeyCreated(**auth_manager.create_api_key(req.name, req.scopes, req.expires_in_days))


@auth_router.get("/api-keys", response_model=list[APIKeyResponse])
async def list_api_keys(auth: dict = Depends(require_auth)) -> list[dict]:
    return auth_manager.list_api_keys()


@auth_router.delete("/api-keys/{key_id}")
async def revoke_api_key(key_id: str, auth: dict = Depends(require_auth)) -> dict:
    if not auth_manager.revoke_api_key(key_id):
        raise HTTPException(status_code=404, detail="API key not found")
    return {"revoked": True, "key_id": key_id}


# ── Chat ──────────────────────────────────────────────────────────────

@router.post("/chat/completions")
async def chat_completions(request: ChatCompletionRequest) -> Any:
    if gateway is None:
        raise HTTPException(status_code=503, detail="GuardRailX not initialised")
    return await gateway.scan_and_forward(request)


# ── Security ──────────────────────────────────────────────────────────

@router.post("/scan")
async def scan_text(text: str) -> dict:
    if gateway is None:
        raise HTTPException(status_code=503, detail="GuardRailX not initialised")
    verdict = await gateway.scan_only(text)
    return verdict.model_dump()


@router.get("/security/events")
async def security_events(limit: int = 100) -> list[dict]:
    if gateway is None:
        raise HTTPException(status_code=503, detail="GuardRailX not initialised")
    return [e.model_dump() for e in gateway.get_events(limit)]


@router.get("/security/stats")
async def security_stats() -> dict:
    if gateway is None:
        raise HTTPException(status_code=503, detail="GuardRailX not initialised")
    return gateway.get_stats()


# ── Metrics ───────────────────────────────────────────────────────────

@router.get("/metrics")
async def prometheus_metrics() -> str:
    return generate_latest().decode()
