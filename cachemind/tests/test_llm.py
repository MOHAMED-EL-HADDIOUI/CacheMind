from __future__ import annotations

import pytest

from app.llm.mock_provider import MockProvider
from app.models.schemas import ChatMessage


@pytest.mark.asyncio
async def test_mock_provider_returns_response():
    provider = MockProvider()
    messages = [ChatMessage(role="user", content="Hello world")]
    response = await provider.generate(messages)
    assert isinstance(response, str)
    assert "Hello world" in response
    assert len(response) > 0
    await provider.close()


@pytest.mark.asyncio
async def test_mock_provider_includes_prompt():
    provider = MockProvider()
    messages = [ChatMessage(role="user", content="What is RAG?")]
    response = await provider.generate(messages)
    assert "What is RAG?" in response
    await provider.close()


@pytest.mark.asyncio
async def test_mock_provider_reversed_message_order():
    provider = MockProvider()
    messages = [
        ChatMessage(role="system", content="You are helpful"),
        ChatMessage(role="user", content="Tell me about caching"),
    ]
    response = await provider.generate(messages)
    assert "caching" in response
    await provider.close()


@pytest.mark.asyncio
async def test_mock_provider_multiple_calls():
    provider = MockProvider()
    r1 = await provider.generate([ChatMessage(role="user", content="A")])
    r2 = await provider.generate([ChatMessage(role="user", content="B")])
    assert "A" in r1 and "B" in r2
    await provider.close()


@pytest.mark.asyncio
async def test_mock_provider_empty_messages():
    provider = MockProvider()
    response = await provider.generate([])
    assert isinstance(response, str)
    await provider.close()
