from __future__ import annotations

from typing import AsyncGenerator

from app.config import settings
from app.llm.base import BaseLLMProvider
from app.models.schemas import ChatMessage


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude API provider with streaming support."""

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or settings.anthropic_api_key
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from anthropic import AsyncAnthropic

            self._client = AsyncAnthropic(api_key=self._api_key)
        return self._client

    async def generate(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        chosen_model = model or settings.openai_default_model
        system_msg = None
        chat_messages = []

        for m in messages:
            if m.role == "system":
                system_msg = m.content
            else:
                chat_messages.append({"role": m.role, "content": m.content})

        kwargs = {
            "model": chosen_model,
            "messages": chat_messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 1024,
        }
        if system_msg:
            kwargs["system"] = system_msg

        response = await self.client.messages.create(**kwargs)
        return response.content[0].text if response.content else ""

    async def generate_stream(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """Stream tokens from Anthropic Claude in real time."""
        import asyncio

        chosen_model = model or settings.openai_default_model
        system_msg = None
        chat_messages = []

        for m in messages:
            if m.role == "system":
                system_msg = m.content
            else:
                chat_messages.append({"role": m.role, "content": m.content})

        kwargs = {
            "model": chosen_model,
            "messages": chat_messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 1024,
            "stream": True,
        }
        if system_msg:
            kwargs["system"] = system_msg

        async with self.client.messages.stream(**kwargs) as stream:
            async for text in stream.text_stream:
                if asyncio.current_task() and asyncio.current_task().cancelled():
                    return
                yield text

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None
