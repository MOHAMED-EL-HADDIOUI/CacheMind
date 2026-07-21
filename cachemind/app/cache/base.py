from __future__ import annotations

from abc import ABC, abstractmethod

from app.models.schemas import CacheEntry


class BaseCache(ABC):
    """Abstract cache backend that every implementation must satisfy."""

    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def disconnect(self) -> None: ...

    # ── CRUD ──────────────────────────────────────────────────────────

    @abstractmethod
    async def store(self, entry: CacheEntry) -> None: ...

    @abstractmethod
    async def get(self, entry_id: str) -> CacheEntry | None: ...

    @abstractmethod
    async def delete(self, entry_id: str) -> bool: ...

    @abstractmethod
    async def clear(self) -> int:
        """Remove all entries. Return count of removed entries."""
        ...

    @abstractmethod
    async def count(self, namespace: str | None = None) -> int: ...

    # ── Search ────────────────────────────────────────────────────────

    @abstractmethod
    async def search_by_embedding(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        model_filter: str | None = None,
        namespace: str | None = None,
    ) -> list[CacheEntry]:
        """Return the most similar cached entries for the given vector."""
        ...

    # ── Hybrid search ─────────────────────────────────────────────────

    async def hybrid_search(
        self,
        query_embedding: list[float],
        query_text: str,
        top_k: int = 5,
        model_filter: str | None = None,
        namespace: str | None = None,
        user_id: str | None = None,
    ) -> list[CacheEntry]:
        """Default: fall back to pure vector search."""
        return await self.search_by_embedding(query_embedding, top_k, model_filter, namespace)

    # ── Distributed locking ───────────────────────────────────────────

    async def acquire_lock(self, key: str, ttl: int = 30) -> bool:
        """Acquire a distributed lock. Default: always succeeds."""
        return True

    async def release_lock(self, key: str) -> None:
        """Release a distributed lock. Default: no-op."""
        pass

    # ── Bulk operations ───────────────────────────────────────────────

    @abstractmethod
    async def delete_by_model(self, model: str) -> int:
        """Remove all entries matching *model*. Return count removed."""
        ...

    @abstractmethod
    async def delete_by_namespace(self, namespace: str) -> int:
        """Remove all entries in *namespace*. Return count removed."""
        ...

    async def cleanup_expired(self) -> int:
        """Remove expired entries. Default no-op for backends without TTL."""
        return 0
