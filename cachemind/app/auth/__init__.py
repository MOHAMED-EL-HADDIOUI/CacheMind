from __future__ import annotations

import hashlib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import jwt
import redis.asyncio as redis

from app.config import settings
from app.observability import get_logger

logger = get_logger("auth")


def _hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """Hash a password with a random salt using PBKDF2-SHA256."""
    if salt is None:
        salt = secrets.token_hex(16)
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex(), salt


def _verify_password(password: str, password_hash: str, salt: str) -> bool:
    """Verify a password against its salt+hash using constant-time comparison."""
    expected_hash, _ = _hash_password(password, salt)
    return secrets.compare_digest(expected_hash, password_hash)


class AuthManager:
    """JWT + API key authentication manager with Redis persistence.

    Falls back to in-memory storage if Redis is not connected (e.g., during tests).
    """

    def __init__(self, redis_url: str | None = None) -> None:
        self.redis_url = redis_url or settings.redis_url
        self._client: redis.Redis | None = None
        self._is_connected = False
        # Key prefixes
        self._users_key = "auth:users"
        self._api_keys_key = "auth:api_keys"
        self._revoked_tokens_key = "auth:revoked_tokens"

        # In-memory fallback for tests / when Redis unavailable
        self._fallback_users: dict[str, dict] = {}
        self._fallback_api_keys: dict[str, dict] = {}
        self._fallback_revoked: set[str] = set()

    async def connect(self) -> None:
        """Connect to Redis."""
        try:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
            await self._client.ping()
            self._is_connected = True
            logger.info("auth_redis_connected", extra={"url": self.redis_url})
        except (ConnectionError, OSError, ValueError) as e:
            logger.warning("auth_redis_unavailable", extra={"error": str(e), "url": self.redis_url})
            self._is_connected = False

    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self._client:
            try:
                await self._client.aclose()
            except Exception:
                pass
            self._client = None
            self._is_connected = False

    # ── User management ────────────────────────────────────────────────
    async def authenticate_user(self, username: str, password: str) -> bool:
        """Authenticate a user by username and password."""
        user_data: dict | None = None

        if self._is_connected:
            try:
                raw = await self._client.hget(self._users_key, username)
                if raw:
                    user_data = json.loads(raw)
            except (json.JSONDecodeError, AttributeError, TypeError):
                pass

        if user_data is None:
            user_dict = self._fallback_users.get(username)
            if user_dict:
                user_data = user_dict

        if not user_data:
            return False

        stored_hash = user_data.get("password_hash", "")
        salt = user_data.get("password_salt", "")
        if not stored_hash or not salt:
            return False

        return _verify_password(password, stored_hash, salt)

    async def create_user(self, username: str, password: str, role: str = "user") -> None:
        """Create a new user (writes to both Redis and fallback)."""
        password_hash, salt = _hash_password(password)
        user_data = {
            "password_hash": password_hash,
            "password_salt": salt,
            "role": role,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        # Write to Redis if connected
        if self._is_connected:
            try:
                await self._client.hset(self._users_key, username, json.dumps(user_data))
            except Exception as e:
                logger.warning("auth_redis_write_failed", extra={"error": str(e)})

        # Always write to fallback
        self._fallback_users[username] = user_data
        logger.info("user_created", extra={"username": username, "role": role})

    # ── API Key management ─────────────────────────────────────────────
    async def create_api_key(
        self,
        name: str,
        scopes: List[str] | None = None,
        expires_in_days: int | None = None,
    ) -> Dict[str, Any]:
        """Create a new API key."""
        key_id = str(uuid.uuid4())[:8]
        raw_key = secrets.token_hex(24)
        full_key = f"{settings.api_key_prefix}{raw_key}"
        # API keys are already high-entropy random tokens; SHA-256 is sufficient.
        key_hash = hashlib.sha256(full_key.encode()).hexdigest()

        now = datetime.now(timezone.utc)
        expires_at = (
            (now + timedelta(days=expires_in_days)).isoformat()
            if expires_in_days
            else None
        )

        key_data = {
            "id": key_id,
            "name": name,
            "key_hash": key_hash,
            "key_salt": "",
            "key_prefix": full_key[:12] + "...",
            "scopes": scopes or ["chat:completions"],
            "created_at": now.isoformat(),
            "expires_at": expires_at,
            "revoked": False,
        }

        # Write to Redis if connected
        if self._is_connected:
            try:
                await self._client.hset(self._api_keys_key, key_id, json.dumps(key_data))
            except Exception as e:
                logger.warning("auth_redis_write_failed", extra={"error": str(e)})

        # Always write to fallback
        self._fallback_api_keys[key_id] = key_data
        logger.info("api_key_created", extra={"key_id": key_id, "key_name": name})

        return {
            **{k: v for k, v in key_data.items() if k not in ("key_hash", "key_salt")},
            "full_key": full_key,
        }

    async def verify_api_key(self, key: str) -> Optional[Dict[str, Any]]:
        """Verify an API key and return its info if valid."""
        key_hash = hashlib.sha256(key.encode()).hexdigest()

        # Try Redis first
        if self._is_connected:
            try:
                all_keys = await self._client.hgetall(self._api_keys_key)
                for stored_key_id, stored_data in all_keys.items():
                    try:
                        data = json.loads(stored_data)
                        if data.get("key_hash") == key_hash and not data.get("revoked", False):
                            expires_at_str = data.get("expires_at")
                            if expires_at_str:
                                expires_at = datetime.fromisoformat(expires_at_str)
                                if expires_at < datetime.now(timezone.utc):
                                    continue
                            return {
                                "id": stored_key_id,
                                "name": data["name"],
                                "key_prefix": data["key_prefix"],
                                "scopes": data["scopes"],
                            }
                    except (json.JSONDecodeError, KeyError):
                        continue
            except Exception:
                pass  # Fall through to fallback

        # Try fallback
        for key_id, data in self._fallback_api_keys.items():
            if data.get("key_hash") == key_hash and not data.get("revoked", False):
                expires_at_str = data.get("expires_at")
                if expires_at_str:
                    try:
                        expires_at = datetime.fromisoformat(expires_at_str)
                        if expires_at < datetime.now(timezone.utc):
                            continue
                    except (ValueError, TypeError):
                        pass
                return {
                    "id": key_id,
                    "name": data["name"],
                    "key_prefix": data["key_prefix"],
                    "scopes": data["scopes"],
                }

        return None

    async def revoke_api_key(self, key_id: str) -> bool:
        """Revoke an API key by its ID."""
        from_redis = False

        if self._is_connected:
            try:
                result = await self._client.hget(self._api_keys_key, key_id)
                if result:
                    data = json.loads(result)
                    data["revoked"] = True
                    await self._client.hset(self._api_keys_key, key_id, json.dumps(data))
                    from_redis = True
            except Exception:
                pass

        # Also revoke in fallback
        if key_id in self._fallback_api_keys:
            self._fallback_api_keys[key_id]["revoked"] = True
            logger.info("api_key_revoked", extra={"key_id": key_id})
            return True

        return from_redis

    async def list_api_keys(self) -> List[Dict[str, Any]]:
        """List all active API keys."""
        seen_ids: set[str] = set()
        result: list[Dict[str, Any]] = []

        # Try Redis first
        if self._is_connected:
            try:
                all_keys = await self._client.hgetall(self._api_keys_key)
                for stored_key_id, stored_data in all_keys.items():
                    try:
                        data = json.loads(stored_data)
                        if data.get("revoked", False):
                            continue
                        seen_ids.add(stored_key_id)
                        result.append({
                            "id": stored_key_id,
                            "name": data["name"],
                            "key_prefix": data["key_prefix"],
                            "scopes": data["scopes"],
                            "created_at": data.get("created_at", datetime.now(timezone.utc).isoformat()),
                            "expires_at": data.get("expires_at"),
                            "revoked": False,
                        })
                    except (json.JSONDecodeError, KeyError):
                        continue
            except Exception:
                pass

        # Add any from fallback not already seen
        for key_id, data in self._fallback_api_keys.items():
            if key_id not in seen_ids and not data.get("revoked", False):
                result.append({
                    "id": key_id,
                    "name": data["name"],
                    "key_prefix": data["key_prefix"],
                    "scopes": data["scopes"],
                    "created_at": data.get("created_at", datetime.now(timezone.utc).isoformat()),
                    "expires_at": data.get("expires_at"),
                    "revoked": False,
                })

        return result

    # ── JWT management ─────────────────────────────────────────────────
    def create_token(self, username: str) -> dict:
        """Create a JWT token for the given username."""
        now = datetime.now(timezone.utc)
        expire = now + timedelta(minutes=settings.jwt_expire_minutes)
        payload = {
            "sub": username,
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
            "jti": str(uuid.uuid4()),
        }
        token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": int(settings.jwt_expire_minutes * 60),
        }

    async def verify_token(self, token: str) -> dict | None:
        """Verify a JWT token and return the payload if valid."""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
            jti = payload.get("jti")
            if not jti:
                return payload

            # Check if revoked in Redis
            if self._is_connected:
                try:
                    if await self._client.sismember(self._revoked_tokens_key, jti):
                        return None
                except Exception:
                    pass

            # Check if revoked in fallback
            if jti in self._fallback_revoked:
                return None

            return payload
        except jwt.InvalidTokenError:
            return None

    async def revoke_token(self, token: str) -> None:
        """Revoke a JWT token by adding its JTI to the revoked set."""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
            jti = payload.get("jti")
            if not jti:
                return

            self._fallback_revoked.add(jti)

            if self._is_connected:
                try:
                    await self._client.sadd(self._revoked_tokens_key, jti)
                except Exception:
                    pass
        except jwt.InvalidTokenError:
            pass

    # ── Cleanup ───────────────────────────────────────────────────────
    async def close(self) -> None:
        """Close the Redis connection."""
        await self.disconnect()


# Singleton instance
auth_manager = AuthManager()