from __future__ import annotations

import asyncio
import hashlib
import random
import uuid
from datetime import datetime, timedelta, timezone

from app.cache.base import BaseCache
from app.config import settings
from app.embeddings.encoder import encoder
from app.models.schemas import CacheEntry


class SemanticCache:
    """High-level semantic cache with hybrid search, distributed locking, and namespace isolation."""

    def __init__(self, backend: BaseCache | None = None) -> None:
        self._backend: BaseCache | None = backend

    @property
    def backend(self) -> BaseCache:
        assert self._backend is not None, "Cache backend not initialised"
        return self._backend

    def set_backend(self, backend: BaseCache) -> None:
        self._backend = backend

    # ── Core operations ───────────────────────────────────────────────

    async def get(
        self,
        prompt: str,
        model: str | None = None,
        namespace: str | None = None,
        user_id: str | None = None,
    ) -> CacheEntry | None:
        query_embedding = encoder.encode(prompt)
        candidates = await self.backend.hybrid_search(
            query_embedding=query_embedding,
            query_text=prompt,
            top_k=1,
            model_filter=model,
            namespace=namespace,
            user_id=user_id,
        )
        if not candidates:
            return None

        best = candidates[0]
        if not best.embedding:
            return None

        similarity = encoder.cosine_similarity(query_embedding, best.embedding)

        if similarity >= settings.cache_similarity_threshold:
            if best.expires_at and best.expires_at < datetime.now(timezone.utc):
                await self.backend.delete(best.id)
                return None
            return best

        return None

    async def set(
        self,
        prompt: str,
        response: str,
        model: str = "",
        namespace: str = "default",
        user_id: str = "",
        ttl: int | None = None,
    ) -> CacheEntry:
        embedding = encoder.encode(prompt)
        ttl_seconds = ttl or settings.cache_ttl_seconds
        now = datetime.now(timezone.utc)
        keywords = list(set(prompt.lower().split()))

        entry = CacheEntry(
            id=str(uuid.uuid4()),
            prompt=prompt,
            embedding=embedding,
            response=response,
            model=model,
            namespace=namespace,
            user_id=user_id,
            keywords=keywords,
            created_at=now,
            expires_at=now + timedelta(seconds=ttl_seconds),
            tokens_saved=0,
        )
        await self.backend.store(entry)
        return entry

    # ── Distributed lock ──────────────────────────────────────────────

    async def get_or_generate(
        self,
        prompt: str,
        generate_fn,
        model: str = "",
        namespace: str = "default",
        user_id: str = "",
    ) -> tuple[CacheEntry, bool]:
        """Get from cache or generate with distributed lock to prevent stampede.

        Returns (entry, was_cached).
        """
        cached = await self.get(prompt, model, namespace, user_id)
        if cached is not None:
            return cached, True

        prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
        lock_key = f"gen:{namespace}:{prompt_hash}"
        acquired = await self.backend.acquire_lock(lock_key, ttl=settings.cache_lock_ttl_seconds)

        if not acquired:
            # Another instance is generating; wait and retry with exponential backoff
            max_retries = 10
            base_delay = 0.05
            for attempt in range(max_retries):
                delay = base_delay * (2 ** attempt) + random.uniform(0, 0.05)
                await asyncio.sleep(min(delay, 1.0))
                cached = await self.get(prompt, model, namespace, user_id)
                if cached is not None:
                    return cached, True
            # Fallback: generate anyway

        try:
            response_text = await generate_fn()
            entry = await self.set(prompt, response_text, model, namespace, user_id)
            return entry, False
        finally:
            if acquired:
                await self.backend.release_lock(lock_key)

    # ── Invalidation ──────────────────────────────────────────────────

    async def invalidate(self, key: str) -> bool:
        return await self.backend.delete(key)

    async def clear(self) -> int:
        return await self.backend.clear()

    async def invalidate_by_model(self, model: str) -> int:
        return await self.backend.delete_by_model(model)

    async def invalidate_by_namespace(self, namespace: str) -> int:
        return await self.backend.delete_by_namespace(namespace)

    async def cleanup_expired(self) -> int:
        return await self.backend.cleanup_expired()

    # ── Stats ─────────────────────────────────────────────────────────

    async def count(self, namespace: str | None = None) -> int:
        return await self.backend.count(namespace)

    @staticmethod
    def estimate_tokens(text: str) -> int:
        return max(len(text) // 4, 1)
