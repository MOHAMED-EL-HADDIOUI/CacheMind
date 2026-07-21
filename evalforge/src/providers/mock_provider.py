from __future__ import annotations

import json
from typing import Any

from evalforge.src.providers.base import BaseProvider


class MockProvider(BaseProvider):
    """Mock provider for testing. Returns deterministic responses."""

    def __init__(self, responses: dict[str, str] | None = None, delay: float = 0.0):
        self._responses = responses or {}
        self._delay = delay

    def generate(
        self,
        prompt: str,
        context: str = "",
        system_prompt: str = "",
        model: str = "mock",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        import time
        if self._delay > 0:
            time.sleep(self._delay)
        return self._responses.get(prompt, f"Mock response for: {prompt[:50]}")

    def list_models(self) -> list[str]:
        return ["mock"]

    def health_check(self) -> bool:
        return True

    def add_response(self, prompt: str, response: str) -> None:
        self._responses[prompt] = response
