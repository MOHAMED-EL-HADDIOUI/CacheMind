from __future__ import annotations

import pytest
import pytest_asyncio

from app.cache.redis_cache import RedisCache
from app.cache.semantic import SemanticCache
from app.config import settings
from app.models.schemas import CacheEntry

TEST_REDIS_URL = settings.redis_url.replace("/0", "/1")


@pytest_asyncio.fixture
async def redis_cache():
    cache = RedisCache(redis_url=TEST_REDIS_URL)
    await cache.connect()
    await cache.clear()
    yield cache
    await cache.clear()
    await cache.disconnect()


@pytest_asyncio.fixture
async def semantic_cache(redis_cache):
    sc = SemanticCache(backend=redis_cache)
    yield sc


# ── RedisCache CRUD ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_store_and_get(redis_cache: RedisCache):
    entry = CacheEntry(id="test-1", prompt="hello", embedding=[0.1]*384, response="world", model="gpt-4")
    await redis_cache.store(entry)
    result = await redis_cache.get("test-1")
    assert result is not None
    assert result.prompt == "hello"
    assert result.response == "world"


@pytest.mark.asyncio
async def test_get_nonexistent(redis_cache: RedisCache):
    result = await redis_cache.get("nonexistent")
    assert result is None


@pytest.mark.asyncio
async def test_delete(redis_cache: RedisCache):
    entry = CacheEntry(id="test-del", prompt="delete me", embedding=[0.1]*384, response="gone")
    await redis_cache.store(entry)
    assert await redis_cache.get("test-del") is not None
    await redis_cache.delete("test-del")
    assert await redis_cache.get("test-del") is None


@pytest.mark.asyncio
async def test_count(redis_cache: RedisCache):
    assert await redis_cache.count() == 0
    for i in range(5):
        await redis_cache.store(CacheEntry(id=f"c{i}", prompt=f"p{i}", embedding=[0.1]*384, response=f"r{i}"))
    assert await redis_cache.count() == 5


@pytest.mark.asyncio
async def test_count_by_namespace(redis_cache: RedisCache):
    await redis_cache.store(CacheEntry(id="n1", prompt="p", embedding=[0.1]*384, response="r", namespace="ns_a"))
    await redis_cache.store(CacheEntry(id="n2", prompt="p", embedding=[0.1]*384, response="r", namespace="ns_b"))
    assert await redis_cache.count("ns_a") == 1
    assert await redis_cache.count("ns_b") == 1


@pytest.mark.asyncio
async def test_clear(redis_cache: RedisCache):
    for i in range(3):
        await redis_cache.store(CacheEntry(id=f"cl{i}", prompt=f"p{i}", embedding=[0.1]*384, response=f"r{i}"))
    removed = await redis_cache.clear()
    assert removed == 3
    assert await redis_cache.count() == 0


@pytest.mark.asyncio
async def test_search_by_embedding(redis_cache: RedisCache):
    entries = [
        CacheEntry(id="s1", prompt="apple", embedding=[1.0]+[0.0]*383, response="r1"),
        CacheEntry(id="s2", prompt="banana", embedding=[0.0]+[1.0]+[0.0]*382, response="r2"),
    ]
    for e in entries:
        await redis_cache.store(e)
    results = await redis_cache.search_by_embedding([1.0]+[0.0]*383, top_k=1)
    assert len(results) == 1
    assert results[0].id == "s1"


@pytest.mark.asyncio
async def test_search_by_embedding_top_k(redis_cache: RedisCache):
    for i in range(5):
        emb = [0.0]*384
        emb[i] = 1.0
        await redis_cache.store(CacheEntry(id=f"t{i}", prompt=f"p{i}", embedding=emb, response=f"r{i}"))
    results = await redis_cache.search_by_embedding([1.0]+[0.0]*383, top_k=3)
    assert len(results) == 3


@pytest.mark.asyncio
async def test_hybrid_search(redis_cache: RedisCache):
    await redis_cache.store(CacheEntry(
        id="h1", prompt="what is python", embedding=[1.0]+[0.0]*383, response="r1",
        keywords=["what", "is", "python"],
    ))
    results = await redis_cache.hybrid_search(
        query_embedding=[1.0]+[0.0]*383, query_text="what is python", top_k=1,
    )
    assert len(results) == 1


@pytest.mark.asyncio
async def test_delete_by_model(redis_cache: RedisCache):
    for i in range(3):
        await redis_cache.store(CacheEntry(id=f"m{i}", prompt=f"p{i}", embedding=[0.1]*384, response=f"r{i}", model="gpt-4"))
    await redis_cache.store(CacheEntry(id="m-other", prompt="other", embedding=[0.1]*384, response="x", model="gpt-3.5"))
    removed = await redis_cache.delete_by_model("gpt-4")
    assert removed == 3
    assert await redis_cache.count() == 1


@pytest.mark.asyncio
async def test_delete_by_namespace(redis_cache: RedisCache):
    await redis_cache.store(CacheEntry(id="ns1", prompt="p", embedding=[0.1]*384, response="r", namespace="ns_x"))
    await redis_cache.store(CacheEntry(id="ns2", prompt="p", embedding=[0.1]*384, response="r", namespace="ns_y"))
    removed = await redis_cache.delete_by_namespace("ns_x")
    assert removed == 1
    assert await redis_cache.count("ns_x") == 0
    assert await redis_cache.count("ns_y") == 1


@pytest.mark.asyncio
async def test_namespace_isolation(redis_cache: RedisCache):
    await redis_cache.store(CacheEntry(id="iso1", prompt="p", embedding=[1.0]+[0.0]*383, response="r1", namespace="tenant_a"))
    await redis_cache.store(CacheEntry(id="iso2", prompt="p", embedding=[0.0]+[1.0]+[0.0]*382, response="r2", namespace="tenant_b"))
    results_a = await redis_cache.search_by_embedding([1.0]+[0.0]*383, top_k=5, namespace="tenant_a")
    results_b = await redis_cache.search_by_embedding([0.0]+[1.0]+[0.0]*382, top_k=5, namespace="tenant_b")
    assert len(results_a) == 1 and results_a[0].id == "iso1"
    assert len(results_b) == 1 and results_b[0].id == "iso2"


@pytest.mark.asyncio
async def test_distributed_lock(redis_cache: RedisCache):
    assert await redis_cache.acquire_lock("test-lock", ttl=5)
    assert not await redis_cache.acquire_lock("test-lock", ttl=5)
    await redis_cache.release_lock("test-lock")
    assert await redis_cache.acquire_lock("test-lock", ttl=5)
    await redis_cache.release_lock("test-lock")


@pytest.mark.asyncio
async def test_keywords_indexed(redis_cache: RedisCache):
    entry = CacheEntry(id="kw1", prompt="hello world", embedding=[0.1]*384, response="r", keywords=["hello", "world"])
    await redis_cache.store(entry)
    result = await redis_cache.get("kw1")
    assert result is not None
    assert "hello" in result.keywords


# ── SemanticCache ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_semantic_cache_set_and_get(semantic_cache: SemanticCache):
    await semantic_cache.set("What is Python?", "Python is a programming language", model="gpt-4")
    result = await semantic_cache.get("What is Python?")
    assert result is not None
    assert result.response == "Python is a programming language"


@pytest.mark.asyncio
async def test_semantic_cache_miss_on_dissimilar(semantic_cache: SemanticCache):
    await semantic_cache.set("What is Python?", "Python is a programming language")
    result = await semantic_cache.get("How do I bake a cake?")
    assert result is None


@pytest.mark.asyncio
async def test_semantic_cache_invalidate(semantic_cache: SemanticCache):
    entry = await semantic_cache.set("test invalidation", "response")
    assert await semantic_cache.get("test invalidation") is not None
    await semantic_cache.invalidate(entry.id)
    assert await semantic_cache.get("test invalidation") is None


@pytest.mark.asyncio
async def test_semantic_cache_clear(semantic_cache: SemanticCache):
    await semantic_cache.set("q1", "r1")
    await semantic_cache.set("q2", "r2")
    removed = await semantic_cache.clear()
    assert removed >= 2
    assert await semantic_cache.count() == 0


@pytest.mark.asyncio
async def test_semantic_cache_invalidate_by_model(semantic_cache: SemanticCache):
    await semantic_cache.set("p1", "r1", model="gpt-4")
    await semantic_cache.set("p2", "r2", model="gpt-3.5")
    removed = await semantic_cache.invalidate_by_model("gpt-4")
    assert removed == 1


@pytest.mark.asyncio
async def test_semantic_cache_namespace(semantic_cache: SemanticCache):
    await semantic_cache.set("p", "r_a", namespace="tenant_a")
    await semantic_cache.set("p", "r_b", namespace="tenant_b")
    result_a = await semantic_cache.get("p", namespace="tenant_a")
    result_b = await semantic_cache.get("p", namespace="tenant_b")
    assert result_a is not None and result_a.response == "r_a"
    assert result_b is not None and result_b.response == "r_b"


@pytest.mark.asyncio
async def test_estimate_tokens(semantic_cache: SemanticCache):
    tokens = semantic_cache.estimate_tokens("hello world")
    assert tokens > 0
    assert isinstance(tokens, int)


@pytest.mark.asyncio
async def test_set_with_custom_ttl(semantic_cache: SemanticCache):
    entry = await semantic_cache.set("ttl test", "response", ttl=60)
    assert entry.expires_at is not None
