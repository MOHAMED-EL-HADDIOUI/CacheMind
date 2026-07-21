from __future__ import annotations

import pytest
import pytest_asyncio

from app.auth import auth_manager
from app.config import settings


class TestJWT:
    def test_create_and_verify_token(self):
        result = auth_manager.create_token("testuser")
        assert "access_token" in result
        token = result["access_token"]
        # verify_token is async now
        import asyncio

        payload = asyncio.run(auth_manager.verify_token(token))
        assert payload is not None
        assert payload["sub"] == "testuser"

    def test_verify_invalid_token(self):
        import asyncio

        assert asyncio.run(auth_manager.verify_token("invalid.token.here")) is None

    def test_revoke_token(self):
        import asyncio

        result = auth_manager.create_token("testuser")
        token = result["access_token"]
        assert asyncio.run(auth_manager.verify_token(token)) is not None
        asyncio.run(auth_manager.revoke_token(token))
        assert asyncio.run(auth_manager.verify_token(token)) is None

    @pytest.mark.asyncio
    async def test_authenticate_user(self):
        # Create user first (this uses the fallback in-memory store since Redis may not be available)
        await auth_manager.create_user("testuser_auth", "testpass123")
        assert await auth_manager.authenticate_user("testuser_auth", "testpass123") is True
        assert await auth_manager.authenticate_user("testuser_auth", "wrong") is False
        assert await auth_manager.authenticate_user("nonexistent", "pass") is False


class TestAPIKeys:
    @pytest.mark.asyncio
    async def test_create_and_verify(self):
        result = await auth_manager.create_api_key("test-key", scopes=["chat:completions"])
        assert result["full_key"].startswith(settings.api_key_prefix)
        key_info = await auth_manager.verify_api_key(result["full_key"])
        assert key_info is not None
        assert key_info["name"] == "test-key"

    @pytest.mark.asyncio
    async def test_revoke_key(self):
        result = await auth_manager.create_api_key("revoke-me")
        key_id = result["id"]
        assert await auth_manager.verify_api_key(result["full_key"]) is not None
        await auth_manager.revoke_api_key(key_id)
        assert await auth_manager.verify_api_key(result["full_key"]) is None

    @pytest.mark.asyncio
    async def test_list_keys(self):
        await auth_manager.create_api_key("list-test")
        keys = await auth_manager.list_api_keys()
        assert any(k["name"] == "list-test" for k in keys)
