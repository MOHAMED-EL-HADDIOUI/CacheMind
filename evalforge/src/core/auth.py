from __future__ import annotations

import hashlib
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from evalforge.src.models.schemas import (
    APIKeyCreate,
    APIKeyCreated,
    APIKeyResponse,
    BenchmarkResult,
    EvalReport,
    Experiment,
    ExperimentConfig,
    LoginRequest,
    RegressionResult,
    TokenResponse,
)


class AuthManager:
    """JWT + API key authentication."""

    def __init__(self, secret_key: str = "change-me", algorithm: str = "HS256", expire_minutes: int = 1440):
        self._secret = secret_key
        self._algorithm = algorithm
        self._expire = expire_minutes
        self._users: dict[str, dict[str, str]] = {
            "admin": {"password": hashlib.sha256("admin".encode()).hexdigest(), "role": "admin"},
        }
        self._api_keys: dict[str, dict[str, Any]] = {}
        self._sessions: dict[str, dict[str, Any]] = {}

    def login(self, request: LoginRequest) -> TokenResponse | None:
        user = self._users.get(request.username)
        if not user:
            return None
        hashed = hashlib.sha256(request.password.encode()).hexdigest()
        if user["password"] != hashed:
            return None
        token = str(uuid.uuid4())
        self._sessions[token] = {
            "username": request.username,
            "role": user["role"],
            "expires_at": time.time() + self._expire * 60,
        }
        return TokenResponse(access_token=token, expires_in=self._expire * 60)

    def verify_token(self, token: str) -> dict[str, Any] | None:
        session = self._sessions.get(token)
        if not session:
            return None
        if time.time() > session["expires_at"]:
            del self._sessions[token]
            return None
        return session

    def create_api_key(self, request: APIKeyCreate) -> APIKeyCreated:
        key_id = str(uuid.uuid4())[:8]
        full_key = f"ef_{uuid.uuid4().hex}"
        key_hash = hashlib.sha256(full_key.encode()).hexdigest()
        self._api_keys[key_hash] = {
            "id": key_id,
            "name": request.name,
            "scopes": request.scopes,
            "created_at": datetime.now(timezone.utc),
            "revoked": False,
        }
        return APIKeyCreated(
            id=key_id,
            name=request.name,
            key_prefix=full_key[:12] + "...",
            scopes=request.scopes,
            created_at=datetime.now(timezone.utc),
            full_key=full_key,
        )

    def verify_api_key(self, key: str) -> dict[str, Any] | None:
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        key_data = self._api_keys.get(key_hash)
        if key_data and not key_data["revoked"]:
            return key_data
        return None

    def revoke_api_key(self, key_id: str) -> bool:
        for key_hash, data in self._api_keys.items():
            if data["id"] == key_id:
                data["revoked"] = True
                return True
        return False

    def list_api_keys(self) -> list[APIKeyResponse]:
        return [
            APIKeyResponse(
                id=data["id"],
                name=data["name"],
                key_prefix="ef_...",
                scopes=data["scopes"],
                created_at=data["created_at"],
                revoked=data["revoked"],
            )
            for data in self._api_keys.values()
        ]
