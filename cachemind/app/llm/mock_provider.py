from __future__ import annotations

import asyncio
import random
from typing import AsyncGenerator

from app.llm.base import BaseLLMProvider
from app.models.schemas import ChatMessage


class MockProvider(BaseLLMProvider):
    """Deterministic mock provider for testing and demos.

    Returns a canned response after a simulated delay so the caching
    behaviour can be observed end-to-end without an API key.
    Supports real token-by-token streaming for development.
    """

    async def generate(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        # Simulate network latency
        await asyncio.sleep(random.uniform(0.05, 0.15))

        last_user_msg = ""
        for msg in reversed(messages):
            if msg.role == "user":
                last_user_msg = msg.content
                break

        return (
            f'This is a mock response for: "{last_user_msg}"\n\n'
            "In production this would come from an actual LLM API."
        )

    async def generate_stream(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """Stream the mock response token by token.

        Each non-whitespace segment (split on " ") is yielded as a separate
        chunk with a small delay to simulate real streaming behaviour.
        """
        text = await self.generate(messages, model, temperature, max_tokens)
        words = text.split(" ")
        for i, word in enumerate(words):
            chunk = word + (" " if i < len(words) - 1 else "")
            yield chunk
            await asyncio.sleep(0.02)  # Simulate token generation time

    async def close(self) -> None:
        pass
