from __future__ import annotations

import time
from collections import defaultdict

from app.config import settings
from app.llm.base import BaseLLMProvider
from app.llm.mock_provider import MockProvider
from app.models.schemas import ChatMessage, ProviderInfo, ProviderStatus
from app.observability import get_logger

logger = get_logger("router")


class ProviderRouter:
    """Intelligent multi-provider LLM router with fallback and cost optimization."""

    def __init__(self) -> None:
        self._providers: dict[str, BaseLLMProvider] = {}
        self._stats: dict[str, dict] = defaultdict(
            lambda: {
                "calls": 0,
                "errors": 0,
                "latencies": [],
                "status": ProviderStatus.HEALTHY,
            }
        )

    def register(self, name: str, provider: BaseLLMProvider) -> None:
        self._providers[name] = provider

    def get_provider(self, name: str) -> BaseLLMProvider | None:
        return self._providers.get(name)

    @property
    def active_provider_name(self) -> str:
        return settings.llm_provider

    # ── Routing strategies ────────────────────────────────────────────

    async def route(
        self,
        messages: list[ChatMessage],
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> tuple[str, str]:
        """Route to the best provider. Returns (provider_name, response_text)."""
        strategy = settings.routing_strategy

        if strategy == "cheapest":
            return await self._route_cheapest(messages, model, temperature, max_tokens)
        elif strategy == "highest_quality":
            return await self._route_highest_quality(messages, model, temperature, max_tokens)
        else:
            return await self._route_fallback(messages, model, temperature, max_tokens)

    async def _route_cheapest(
        self,
        messages: list[ChatMessage],
        model: str,
        temperature: float,
        max_tokens: int | None,
    ) -> tuple[str, str]:
        cost_map = {
            "deepseek": settings.cost_per_1k_tokens.get("deepseek-chat", 0.00014),
            "ollama": 0.0,
            "mock": 0.0,
            "openai": settings.cost_per_1k_tokens.get("gpt-4o-mini", 0.00015),
            "anthropic": settings.cost_per_1k_tokens.get("claude-3-haiku", 0.00025),
        }
        sorted_providers = sorted(
            [p for p in self._providers if self._stats[p]["status"] != ProviderStatus.UNHEALTHY],
            key=lambda p: cost_map.get(p, 999),
        )
        return await self._try_providers(sorted_providers, messages, model, temperature, max_tokens)

    async def _route_highest_quality(
        self,
        messages: list[ChatMessage],
        model: str,
        temperature: float,
        max_tokens: int | None,
    ) -> tuple[str, str]:
        quality_order = ["openai", "anthropic", "gemini", "deepseek", "ollama", "mock"]
        available = [
            p
            for p in quality_order
            if p in self._providers and self._stats[p]["status"] != ProviderStatus.UNHEALTHY
        ]
        return await self._try_providers(available, messages, model, temperature, max_tokens)

    async def _route_fallback(
        self,
        messages: list[ChatMessage],
        model: str,
        temperature: float,
        max_tokens: int | None,
    ) -> tuple[str, str]:
        order = settings.provider_fallback_order
        available = [p for p in order if p in self._providers]
        if not available:
            available = list(self._providers.keys())
        return await self._try_providers(available, messages, model, temperature, max_tokens)

    async def _try_providers(
        self,
        provider_order: list[str],
        messages: list[ChatMessage],
        model: str,
        temperature: float,
        max_tokens: int | None,
    ) -> tuple[str, str]:
        for name in provider_order:
            provider = self._providers.get(name)
            if not provider:
                continue
            try:
                start = time.time()
                text = await provider.generate(messages, model, temperature, max_tokens)
                elapsed = (time.time() - start) * 1000
                self._stats[name]["calls"] += 1
                self._stats[name]["latencies"].append(elapsed)
                if len(self._stats[name]["latencies"]) > 100:
                    self._stats[name]["latencies"] = self._stats[name]["latencies"][-100:]
                self._stats[name]["status"] = ProviderStatus.HEALTHY
                return name, text
            except Exception as exc:
                self._stats[name]["errors"] += 1
                total = self._stats[name]["calls"] + self._stats[name]["errors"]
                logger.warning(
                    "provider_error",
                    extra={
                        "provider": name,
                        "error": str(exc),
                        "error_type": type(exc).__name__,
                        "total_calls": total,
                        "error_count": self._stats[name]["errors"],
                    },
                )
                if total > 5 and self._stats[name]["errors"] / total > 0.5:
                    self._stats[name]["status"] = ProviderStatus.UNHEALTHY
                    logger.error(
                        "provider_unhealthy",
                        extra={"provider": name, "error_rate": self._stats[name]["errors"] / total},
                    )
                continue

        # Fallback to mock
        if "mock" in self._providers:
            text = await self._providers["mock"].generate(messages, model, temperature, max_tokens)
            return "mock", text

        raise RuntimeError("All LLM providers failed")

    # ── Stats ─────────────────────────────────────────────────────────

    def get_provider_stats(self) -> list[ProviderInfo]:
        result = []
        # Include all registered providers, even if not yet called
        all_names = set(self._providers.keys()) | set(self._stats.keys())
        for name in sorted(all_names):
            stats = self._stats[name]
            avg_latency = (
                sum(stats["latencies"]) / len(stats["latencies"]) if stats["latencies"] else 0
            )
            total = stats["calls"] + stats["errors"]
            error_rate = stats["errors"] / total if total > 0 else 0
            result.append(
                ProviderInfo(
                    name=name,
                    status=stats["status"],
                    latency_ms=round(avg_latency, 1),
                    error_rate=round(error_rate, 4),
                )
            )
        return result


def create_provider(name: str) -> BaseLLMProvider:
    if name == "openai":
        from app.llm.openai_provider import OpenAIProvider

        return OpenAIProvider()
    elif name == "anthropic":
        from app.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider()
    elif name == "gemini":
        from app.llm.gemini_provider import GeminiProvider

        return GeminiProvider()
    elif name in ("deepseek", "ollama"):
        # OpenAI-compatible APIs
        from app.llm.openai_provider import OpenAIProvider

        p = OpenAIProvider()
        return p
    return MockProvider()


router = ProviderRouter()
