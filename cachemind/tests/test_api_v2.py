from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app, semantic_cache, llm_provider
from app.auth import auth_manager
from app.cache.redis_cache import RedisCache
from app.config import settings
from app.llm.mock_provider import MockProvider
from app.api.routes import init_routes

TEST_REDIS_URL = settings.redis_url.replace("/0", "/5")


@pytest_asyncio.fixture
async def client():
    # Initialize cache and provider for tests
    backend = RedisCache(redis_url=TEST_REDIS_URL)
    await backend.connect()
    await backend.clear()
    semantic_cache.set_backend(backend)
    mock_llm = MockProvider()
    init_routes(semantic_cache, mock_llm)

    # Create default admin user for tests (uses in-memory fallback)
    await auth_manager.create_user("admin", "admin", role="admin")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        # Create an API key for authenticated requests
        key_result = await auth_manager.create_api_key("test-suite-key", scopes=["chat:completions"])
        c.headers["Authorization"] = f"Bearer {key_result['full_key']}"
        yield c

    await backend.clear()
    await mock_llm.close()
    await backend.disconnect()


class TestAPIv2:
    @pytest.mark.asyncio
    async def test_root(self, client: AsyncClient):
        resp = await client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["version"] == "2.0.0"

    @pytest.mark.asyncio
    async def test_health(self, client: AsyncClient):
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_login(self, client: AsyncClient):
        resp = await client.post("/auth/login", json={"username": "admin", "password": "admin"})
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    @pytest.mark.asyncio
    async def test_login_invalid(self, client: AsyncClient):
        resp = await client.post("/auth/login", json={"username": "admin", "password": "wrong"})
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_chat_completions(self, client: AsyncClient):
        resp = await client.post("/v1/chat/completions", json={
            "model": "gpt-4",
            "messages": [{"role": "user", "content": "Hello"}],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "choices" in data
        assert len(data["choices"]) > 0

    @pytest.mark.asyncio
    async def test_chat_stream(self, client: AsyncClient):
        resp = await client.post("/v1/chat/completions", json={
            "model": "gpt-4",
            "messages": [{"role": "user", "content": "Hello"}],
            "stream": True,
        }, timeout=10.0)
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_cache_stats(self, client: AsyncClient):
        resp = await client.get("/v1/cache/stats")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_benchmark(self, client: AsyncClient):
        resp = await client.post("/v1/benchmark", timeout=60.0)
        assert resp.status_code == 200
        data = resp.json()
        assert "hit_rate" in data
        assert "estimated_savings_usd" in data

    @pytest.mark.asyncio
    async def test_analytics_summary(self, client: AsyncClient):
        resp = await client.get("/v1/analytics/summary")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_quality_report(self, client: AsyncClient):
        resp = await client.get("/v1/quality/report")
        assert resp.status_code == 200
        data = resp.json()
        assert "current_threshold" in data

    @pytest.mark.asyncio
    async def test_tenants(self, client: AsyncClient):
        resp = await client.post("/v1/tenants?name=TestTenant")
        assert resp.status_code == 200
        resp = await client.get("/v1/tenants")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    @pytest.mark.asyncio
    async def test_metrics_endpoint(self, client: AsyncClient):
        resp = await client.get("/v1/metrics")
        assert resp.status_code == 200
