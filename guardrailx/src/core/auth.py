from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from src.config import settings


class AuthManager:
    def __init__(self) -> None:
        self._users: dict[str, dict] = {
            "admin": {
                "password_hash": hashlib.sha256("admin".encode()).hexdigest(),
                "role": "admin",
            }
        }
        self._api_keys: dict[str, dict] = {}
        self._revoked_tokens: set[str] = set()

    # ── JWT ───────────────────────────────────────────────────────────

    def create_token(self, username: str) -> dict:
        now = datetime.now(timezone.utc)
        expire = now + timedelta(minutes=settings.jwt_expire_minutes)
        payload = {
            "sub": username,
            "iat": now.timestamp(),
            "exp": expire.timestamp(),
            "jti": str(uuid.uuid4()),
        }
        token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
        return {"access_token": token, "token_type": "bearer", "expires_in": settings.jwt_expire_minutes * 60}

    def verify_token(self, token: str) -> dict | None:
        if token in self._revoked_tokens:
            return None
        try:
            return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        except jwt.InvalidTokenError:
            return None

    def revoke_token(self, token: str) -> None:
        self._revoked_tokens.add(token)

    # ── Users ─────────────────────────────────────────────────────────

    def authenticate_user(self, username: str, password: str) -> bool:
        user = self._users.get(username)
        if not user:
            return False
        return user["password_hash"] == hashlib.sha256(password.encode()).hexdigest()

    # ── API Keys ──────────────────────────────────────────────────────

    def create_api_key(self, name: str, scopes: list[str] | None = None, expires_in_days: int | None = None) -> dict:
        key_id = str(uuid.uuid4())[:8]
        raw_key = secrets.token_hex(24)
        full_key = f"{settings.api_key_prefix}{raw_key}"
        key_hash = hashlib.sha256(full_key.encode()).hexdigest()
        now = datetime.now(timezone.utc)

        entry = {
            "id": key_id, "name": name, "key_hash": key_hash,
            "key_prefix": full_key[:12] + "...",
            "scopes": scopes or ["chat:completions"],
            "created_at": now,
            "expires_at": now + timedelta(days=expires_in_days) if expires_in_days else None,
            "revoked": False,
        }
        self._api_keys[key_id] = entry
        return {**{k: v for k, v in entry.items() if k != "key_hash"}, "full_key": full_key}

    def verify_api_key(self, key: str) -> dict | None:
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        now = datetime.now(timezone.utc)
        for kid, entry in self._api_keys.items():
            if entry["key_hash"] == key_hash:
                if entry["revoked"]:
                    return None
                if entry["expires_at"] and entry["expires_at"] < now:
                    return None
                return {"key_id": kid, "name": entry["name"], "scopes": entry["scopes"]}
        return None

    def revoke_api_key(self, key_id: str) -> bool:
        entry = self._api_keys.get(key_id)
        if entry:
            entry["revoked"] = True
            return True
        return False

    def list_api_keys(self) -> list[dict]:
        return [{k: v for k, v in e.items() if k != "key_hash"} for e in self._api_keys.values()]


auth_manager = AuthManager()
