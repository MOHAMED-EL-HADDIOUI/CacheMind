from __future__ import annotations

import pytest

from app.router import ProviderRouter, create_provider
from app.llm.mock_provider import MockProvider
from app.models.schemas import ChatMessage


class TestProviderRouter:
    def test_register_and_get(self):
        r = ProviderRouter()
        mock = MockProvider()
        r.register("mock", mock)
        assert r.get_provider("mock") is mock

    @pytest.mark.asyncio
    async def test_route_cheapest(self):
        from app.config import settings
        original = settings.routing_strategy
        settings.routing_strategy = "cheapest"
        try:
            r = ProviderRouter()
            r.register("mock", MockProvider())
            name, text = await r.route(
                messages=[ChatMessage(role="user", content="hello")],
            )
            assert name == "mock"
            assert "hello" in text.lower() or len(text) > 0
        finally:
            settings.routing_strategy = original

    @pytest.mark.asyncio
    async def test_route_fallback(self):
        from app.config import settings
        original = settings.routing_strategy
        settings.routing_strategy = "fallback"
        try:
            r = ProviderRouter()
            r.register("mock", MockProvider())
            name, text = await r.route(
                messages=[ChatMessage(role="user", content="test")],
            )
            assert name == "mock"
        finally:
            settings.routing_strategy = original

    def test_provider_stats(self):
        r = ProviderRouter()
        r.register("mock", MockProvider())
        stats = r.get_provider_stats()
        assert len(stats) >= 1
        assert stats[0].name == "mock"

    def test_create_mock_provider(self):
        p = create_provider("mock")
        assert isinstance(p, MockProvider)
