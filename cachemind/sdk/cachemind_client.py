"""
CacheMind Python SDK

Lightweight client for interacting with CacheMind API.
"""
from __future__ import annotations

import httpx


class CacheMind:
    """Python client for CacheMind LLM Gateway."""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        api_key: str | None = None,
        timeout: float = 30.0,
    ):
        self.base_url = base_url.rstrip("/")
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.AsyncClient(base_url=self.base_url, headers=headers, timeout=timeout)
        self._sync_client = httpx.Client(base_url=self.base_url, headers=headers, timeout=timeout)

    # ── Async interface ───────────────────────────────────────────────

    async def chat(
        self,
        messages: list[dict],
        model: str = "gpt-4",
        temperature: float = 0.7,
        stream: bool = False,
    ) -> dict:
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
        }
        resp = await self._client.post("/v1/chat/completions", json=payload)
        resp.raise_for_status()
        return resp.json()

    async def stats(self) -> dict:
        resp = await self._client.get("/v1/cache/stats")
        resp.raise_for_status()
        return resp.json()

    async def clear_cache(self, namespace: str | None = None) -> dict:
        params = {"namespace": namespace} if namespace else {}
        resp = await self._client.post("/v1/cache/clear", params=params)
        resp.raise_for_status()
        return resp.json()

    async def benchmark(self) -> dict:
        resp = await self._client.post("/v1/benchmark", timeout=60.0)
        resp.raise_for_status()
        return resp.json()

    async def health(self) -> dict:
        resp = await self._client.get("/health")
        resp.raise_for_status()
        return resp.json()

    async def analytics(self, model: str | None = None) -> dict:
        params = {"model": model} if model else {}
        resp = await self._client.get("/v1/analytics/summary", params=params)
        resp.raise_for_status()
        return resp.json()

    async def quality_report(self) -> dict:
        resp = await self._client.get("/v1/quality/report")
        resp.raise_for_status()
        return resp.json()

    # ── Sync interface ────────────────────────────────────────────────

    def chat_sync(
        self,
        messages: list[dict],
        model: str = "gpt-4",
        temperature: float = 0.7,
    ) -> dict:
        payload = {"model": model, "messages": messages, "temperature": temperature}
        resp = self._sync_client.post("/v1/chat/completions", json=payload)
        resp.raise_for_status()
        return resp.json()

    def stats_sync(self) -> dict:
        resp = self._sync_client.get("/v1/cache/stats")
        resp.raise_for_status()
        return resp.json()

    # ── Cleanup ───────────────────────────────────────────────────────

    async def close(self):
        await self._client.aclose()

    def close_sync(self):
        self._sync_client.close()


# ── Usage example ─────────────────────────────────────────────────────

async def example():
    client = CacheMind(api_key="cm_your_key")

    # Chat
    response = await client.chat([
        {"role": "user", "content": "What is RAG?"}
    ])
    print(response["choices"][0]["message"]["content"])

    # Stats
    stats = await client.stats()
    print(f"Hit rate: {stats['hit_rate']}%")

    await client.close()
