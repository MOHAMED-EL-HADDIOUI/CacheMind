from __future__ import annotations

from typing import Any

from evalforge.src.providers.base import BaseProvider


class AnthropicProvider(BaseProvider):
    """Anthropic Claude provider."""

    def __init__(self, api_key: str | None = None):
        import os
        self._api_key = api_key or os.getenv("ANTHROPIC_API_KEY", "")

    def generate(
        self,
        prompt: str,
        context: str = "",
        system_prompt: str = "",
        model: str = "claude-3-sonnet-20240229",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=self._api_key)
            full_prompt = f"Context: {context}\n\n{prompt}" if context else prompt
            kwargs: dict[str, Any] = {
                "model": model,
                "max_tokens": max_tokens or 1024,
                "messages": [{"role": "user", "content": full_prompt}],
            }
            if system_prompt:
                kwargs["system"] = system_prompt
            response = client.messages.create(**kwargs)
            return response.content[0].text
        except Exception as e:
            return f"Error: {e}"

    def list_models(self) -> list[str]:
        return ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"]

    def health_check(self) -> bool:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self._api_key)
            client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=10,
                messages=[{"role": "user", "content": "hi"}],
            )
            return True
        except Exception:
            return False
