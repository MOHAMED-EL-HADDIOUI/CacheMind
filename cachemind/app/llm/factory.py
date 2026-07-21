from __future__ import annotations

from app.config import settings
from app.llm.base import BaseLLMProvider


def create_llm_provider() -> BaseLLMProvider:
    provider_name = settings.llm_provider.lower()
    if provider_name == "openai":
        from app.llm.openai_provider import OpenAIProvider

        return OpenAIProvider()
    elif provider_name == "mock":
        from app.llm.mock_provider import MockProvider

        return MockProvider()
    else:
        raise ValueError(f"Unknown LLM provider: {provider_name!r}. Choose 'openai' or 'mock'.")
