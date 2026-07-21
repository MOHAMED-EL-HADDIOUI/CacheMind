from __future__ import annotations

import asyncio
from typing import AsyncGenerator

from openai import AsyncOpenAI

from app.config import settings
from app.llm.base import BaseLLMProvider
from app.models.schemas import ChatMessage


class OpenAIProvider(BaseLLMProvider):
    """OpenAI-compatible LLM provider with real streaming support."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self._api_key = api_key or settings.openai_api_key
        self._base_url = base_url or settings.openai_base_url
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self._api_key,
                base_url=self._base_url,
            )
        return self._client

    async def generate(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        chosen_model = model or settings.openai_default_model
        kwargs: dict = {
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
        """Stream tokens from OpenAI in real time via SSE.

        Each yielded value is a single content delta token from the API.
        Handles cancellation via the calling task's CancelledError.
        The generator exits cleanly when the stream completes or is cancelled.
        """
        chosen_model = model or settings.openai_default_model
        kwargs: dict = {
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
                # Check for cancellation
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
