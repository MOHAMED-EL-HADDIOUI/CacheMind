from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncGenerator

from app.models.schemas import ChatMessage


class BaseLLMProvider(ABC):
    """Abstract LLM provider interface.

    Supports both non-streaming (generate) and streaming (generate_stream) modes.
    """

    @abstractmethod
    async def generate(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        """Send messages to the LLM and return the complete response text."""
        ...

    async def generate_stream(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """Stream tokens from the LLM one at a time.

        Default implementation: yield the full response in a single chunk.
        Subclasses that support real streaming (OpenAI, Anthropic, Gemini)
        should override this with their own async generator.
        """
        text = await self.generate(messages, model, temperature, max_tokens)
        yield text

    @abstractmethod
    async def close(self) -> None: ...
