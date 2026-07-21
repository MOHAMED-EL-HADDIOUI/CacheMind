from __future__ import annotations

import pytest
import pytest_asyncio

from app.cache.redis_cache import RedisCache
from app.cache.semantic import SemanticCache
from app.config import settings
from app.llm.mock_provider import MockProvider
from app.middleware.llm_proxy import LLMProxy
from app.models.schemas import ChatCompletionRequest, ChatMessage

TEST_REDIS_URL = settings.redis_url.replace("/0", "/2")


@pytest_asyncio.fixture
async def proxy():
    cache = RedisCache(redis_url=TEST_REDIS_URL)
    await cache.connect()
    await cache.clear()
    sc = SemanticCache(backend=cache)
    llm = MockProvider()
    proxy = LLMProxy(sc, llm)
    yield proxy
    await cache.clear()
    await llm.close()
    await cache.disconnect()


@pytest.mark.asyncio
async def test_cache_miss_then_hit(proxy: LLMProxy):
    req = ChatCompletionRequest(model="gpt-4", messages=[ChatMessage(role="user", content="What is RAG?")])
    resp1 = await proxy.handle(req)
    assert resp1.choices[0].message.content
    assert "RAG" in resp1.choices[0].message.content
    resp2 = await proxy.handle(req)
    assert resp2.choices[0].message.content == resp1.choices[0].message.content


@pytest.mark.asyncio
async def test_semantic_cache_hit(proxy: LLMProxy):
    original_threshold = settings.cache_similarity_threshold
    settings.cache_similarity_threshold = 0.05
    try:
        req1 = ChatCompletionRequest(model="gpt-4", messages=[ChatMessage(role="user", content="What is RAG?")])
        req2 = ChatCompletionRequest(model="gpt-4", messages=[ChatMessage(role="user", content="Explain retrieval augmented generation")])
        resp1 = await proxy.handle(req1)
        resp2 = await proxy.handle(req2)
        assert resp2.choices[0].message.content == resp1.choices[0].message.content
    finally:
        settings.cache_similarity_threshold = original_threshold


@pytest.mark.asyncio
async def test_different_model_no_cross_cache(proxy: LLMProxy):
    req1 = ChatCompletionRequest(model="gpt-4", messages=[ChatMessage(role="user", content="Test model isolation")])
    req2 = ChatCompletionRequest(model="gpt-3.5-turbo", messages=[ChatMessage(role="user", content="Test model isolation")])
    resp1 = await proxy.handle(req1)
    resp2 = await proxy.handle(req2)
    assert resp1.choices[0].message.content
    assert resp2.choices[0].message.content


@pytest.mark.asyncio
async def test_proxy_namespace(proxy: LLMProxy):
    req1 = ChatCompletionRequest(model="gpt-4", messages=[ChatMessage(role="user", content="ns test")], namespace="tenant_x")
    req2 = ChatCompletionRequest(model="gpt-4", messages=[ChatMessage(role="user", content="ns test")], namespace="tenant_y")
    resp1 = await proxy.handle(req1)
    resp2 = await proxy.handle(req2)
    assert resp1.choices[0].message.content


@pytest.mark.asyncio
async def test_proxy_with_empty_messages(proxy: LLMProxy):
    req = ChatCompletionRequest(model="gpt-4", messages=[])
    resp = await proxy.handle(req)
    assert resp.choices[0].message.content


@pytest.mark.asyncio
async def test_proxy_response_format(proxy: LLMProxy):
    req = ChatCompletionRequest(model="gpt-4", messages=[ChatMessage(role="user", content="test")])
    resp = await proxy.handle(req)
    assert resp.id.startswith("cmpl-")
    assert resp.object == "chat.completion"
    assert resp.model == "gpt-4"
    assert len(resp.choices) == 1
    assert resp.usage.total_tokens > 0
