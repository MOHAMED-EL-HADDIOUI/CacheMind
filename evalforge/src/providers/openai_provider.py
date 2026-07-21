from __future__ import annotations

import os

from evalforge.src.providers.base import BaseProvider


class OpenAIProvider(BaseProvider):
    """OpenAI API provider."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self._api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self._base_url = base_url or "https://api.openai.com/v1"

    def generate(
        self,
        prompt: str,
        context: str = "",
        system_prompt: str = "",
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self._api_key, base_url=self._base_url)
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            if context:
                messages.append({"role": "user", "content": f"Context: {context}\n\n{prompt}"})
            else:
                messages.append({"role": "user", "content": prompt})

            kwargs: dict[str, Any] = {"model": model, "messages": messages, "temperature": temperature}
            if max_tokens:
                kwargs["max_tokens"] = max_tokens

            response = client.chat.completions.create(**kwargs)
            return response.choices[0].message.content or ""
        except Exception as e:
            return f"Error: {e}"

    def list_models(self) -> list[str]:
        return ["gpt-4", "gpt-4-turbo", "gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"]

    def health_check(self) -> bool:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self._api_key, base_url=self._base_url)
            client.models.list()
            return True
        except Exception:
            return False
