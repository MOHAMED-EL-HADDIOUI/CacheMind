from __future__ import annotations

from typing import AsyncGenerator

from app.config import settings
from app.llm.base import BaseLLMProvider
from app.models.schemas import ChatMessage


class GeminiProvider(BaseLLMProvider):
    """Google Gemini API provider with streaming support via OpenAI-compatible endpoint."""

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or settings.gemini_api_key
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from openai import AsyncOpenAI

            self._client = AsyncOpenAI(
                api_key=self._api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            )
        return self._client

    async def generate(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        chosen_model = model or "gemini-2.0-flash"
        kwargs = {
            "model": chosen_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        response = await self.client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    async def generate_stream(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """Stream tokens from Gemini in real time."""
        import asyncio

        chosen_model = model or "gemini-2.0-flash"
        kwargs = {
            "model": chosen_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "stream": True,
            "stream_options": {"include_usage": False},
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        stream = await self.client.chat.completions.create(**kwargs)
        try:
            async for chunk in stream:
                if asyncio.current_task() and asyncio.current_task().cancelled():
                    await stream.close()
                    return
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta and delta.content:
                        yield delta.content
        except asyncio.CancelledError:
            await stream.close()
            return

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None
