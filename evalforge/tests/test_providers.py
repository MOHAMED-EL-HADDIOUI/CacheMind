import pytest
from evalforge.src.providers.mock_provider import MockProvider
from evalforge.src.providers.base import BaseProvider


class TestMockProvider:
    def test_init(self):
        p = MockProvider()
        assert p._responses == {}
        assert p._delay == 0.0

    def test_generate_default(self):
        p = MockProvider()
        result = p.generate("hello")
        assert "Mock response for" in result

    def test_generate_custom_response(self):
        p = MockProvider(responses={"hello": "world"})
        result = p.generate("hello")
        assert result == "world"

    def test_add_response(self):
        p = MockProvider()
        p.add_response("q", "a")
        assert p.generate("q") == "a"

    def test_list_models(self):
        p = MockProvider()
        assert p.list_models() == ["mock"]

    def test_health_check(self):
        p = MockProvider()
        assert p.health_check() is True

    def test_generate_with_context(self):
        p = MockProvider()
        result = p.generate("hello", context="ctx")
        assert "Mock response" in result

    def test_generate_with_system_prompt(self):
        p = MockProvider()
        result = p.generate("hello", system_prompt="sys")
        assert "Mock response" in result

    def test_generate_with_temperature(self):
        p = MockProvider()
        result = p.generate("hello", temperature=0.5)
        assert "Mock response" in result

    def test_generate_with_max_tokens(self):
        p = MockProvider()
        result = p.generate("hello", max_tokens=100)
        assert "Mock response" in result

    def test_generate_with_model(self):
        p = MockProvider()
        result = p.generate("hello", model="gpt-4")
        assert "Mock response" in result


class TestBaseProvider:
    def test_is_abstract(self):
        assert hasattr(BaseProvider, "generate")
        assert hasattr(BaseProvider, "list_models")
        assert hasattr(BaseProvider, "health_check")
