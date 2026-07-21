from __future__ import annotations

import asyncio
import random


class MockLLMProvider:
    """Mock LLM for testing evaluations."""

    async def generate(self, messages: list[dict], model: str = "") -> str:
        await asyncio.sleep(random.uniform(0.01, 0.05))
        for msg in reversed(messages):
            if msg.get("role") == "user":
                return f"Mock response for: {msg['content']}"
        return "Mock response"


class OpenAIProvider:
    """OpenAI-compatible provider."""

    def __init__(self, api_key: str = "", base_url: str = "") -> None:
        self.api_key = api_key
        self.base_url = base_url

    async def generate(self, messages: list[dict], model: str = "") -> str:
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.api_key, base_url=self.base_url or None)
            response = await client.chat.completions.create(
                model=model or "gpt-4",
                messages=messages,
                temperature=0.7,
            )
            return response.choices[0].message.content or ""
        except Exception:
            return "Error: provider unavailable"


def create_provider(name: str, **kwargs) -> MockLLMProvider | OpenAIProvider:
    if name == "openai":
        return OpenAIProvider(**kwargs)
    return MockLLMProvider()
