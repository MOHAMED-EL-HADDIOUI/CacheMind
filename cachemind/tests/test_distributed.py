from __future__ import annotations

import pytest
import pytest_asyncio

from app.cache.redis_cache import RedisCache
from app.config import settings

TEST_REDIS_URL = settings.redis_url.replace("/0", "/4")


@pytest_asyncio.fixture
async def redis_cache():
    cache = RedisCache(redis_url=TEST_REDIS_URL)
    await cache.connect()
    await cache.clear()
    yield cache
    await cache.clear()
    await cache.disconnect()


class TestDistributedLocking:
    @pytest.mark.asyncio
    async def test_acquire_and_release(self, redis_cache: RedisCache):
        assert await redis_cache.acquire_lock("test-lock", ttl=10) is True
        # Second acquire should fail
        assert await redis_cache.acquire_lock("test-lock", ttl=10) is False
        await redis_cache.release_lock("test-lock")
        # Should be able to acquire again
        assert await redis_cache.acquire_lock("test-lock", ttl=10) is True
        await redis_cache.release_lock("test-lock")

    @pytest.mark.asyncio
    async def test_lock_expires(self, redis_cache: RedisCache):
        assert await redis_cache.acquire_lock("short-lock", ttl=1) is True
        import asyncio
        await asyncio.sleep(1.5)
        assert await redis_cache.acquire_lock("short-lock", ttl=10) is True
        await redis_cache.release_lock("short-lock")


class TestNamespaceOperations:
    @pytest.mark.asyncio
    async def test_count_by_namespace(self, redis_cache: RedisCache):
        from app.models.schemas import CacheEntry
        for i in range(3):
            await redis_cache.store(CacheEntry(
                id=f"ns-a-{i}", prompt=f"p{i}", embedding=[0.1]*384,
                response=f"r{i}", namespace="tenant_a",
            ))
        for i in range(2):
            await redis_cache.store(CacheEntry(
                id=f"ns-b-{i}", prompt=f"p{i}", embedding=[0.1]*384,
                response=f"r{i}", namespace="tenant_b",
            ))
        assert await redis_cache.count("tenant_a") == 3
        assert await redis_cache.count("tenant_b") == 2

    @pytest.mark.asyncio
    async def test_delete_by_namespace(self, redis_cache: RedisCache):
        from app.models.schemas import CacheEntry
        for i in range(3):
            await redis_cache.store(CacheEntry(
                id=f"del-ns-{i}", prompt=f"p{i}", embedding=[0.1]*384,
                response=f"r{i}", namespace="to_delete",
            ))
        removed = await redis_cache.delete_by_namespace("to_delete")
        assert removed == 3
        assert await redis_cache.count("to_delete") == 0

    @pytest.mark.asyncio
    async def test_namespace_isolation(self, redis_cache: RedisCache):
        from app.models.schemas import CacheEntry
        await redis_cache.store(CacheEntry(
            id="iso-a", prompt="shared prompt", embedding=[1.0]+[0.0]*383,
            response="response A", namespace="alpha",
        ))
        await redis_cache.store(CacheEntry(
            id="iso-b", prompt="shared prompt", embedding=[1.0]+[0.0]*383,
            response="response B", namespace="beta",
        ))
        results = await redis_cache.search_by_embedding(
            [1.0]+[0.0]*383, top_k=10, namespace="alpha",
        )
        assert all(r.namespace == "alpha" for r in results)


class TestHybridSearch:
    @pytest.mark.asyncio
    async def test_hybrid_search(self, redis_cache: RedisCache):
        from app.models.schemas import CacheEntry
        await redis_cache.store(CacheEntry(
            id="hyb-1", prompt="kubernetes deployment guide",
            embedding=[1.0]+[0.0]*383, response="k8s guide",
            namespace="default", keywords=["kubernetes", "deployment", "guide"],
        ))
        await redis_cache.store(CacheEntry(
            id="hyb-2", prompt="docker container tutorial",
            embedding=[0.0]+[1.0]+[0.0]*382, response="docker tutorial",
            namespace="default", keywords=["docker", "container", "tutorial"],
        ))
        results = await redis_cache.hybrid_search(
            query_embedding=[1.0]+[0.0]*383,
            query_text="kubernetes deployment",
            top_k=2,
            namespace="default",
        )
        assert len(results) > 0
        assert results[0].id == "hyb-1"
