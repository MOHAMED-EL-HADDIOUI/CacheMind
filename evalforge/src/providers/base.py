from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseProvider(ABC):
    """Base class for LLM providers."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        context: str = "",
        system_prompt: str = "",
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        ...

    @abstractmethod
    def list_models(self) -> list[str]:
        ...

    @abstractmethod
    def health_check(self) -> bool:
        ...
