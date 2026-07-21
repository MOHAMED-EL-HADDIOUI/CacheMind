from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import redis.asyncio as redis

from app.cache.base import BaseCache
from app.config import settings
from app.models.schemas import CacheEntry


class RedisCache(BaseCache):
    """Redis-backed cache with hybrid search and distributed locking."""

    def __init__(self, redis_url: str | None = None) -> None:
        self._url = redis_url or settings.redis_url
        self._prefix = settings.redis_key_prefix
        self._client: redis.Redis | None = None

    @property
    def client(self) -> redis.Redis:
        assert self._client is not None, "Call connect() first"
        return self._client

    # ── Lifecycle ─────────────────────────────────────────────────────

    async def connect(self) -> None:
        self._client = redis.from_url(self._url, decode_responses=False)
        await self._client.ping()

    async def disconnect(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    # ── Key helpers ───────────────────────────────────────────────────

    def _entry_key(self, entry_id: str) -> str:
        return f"{self._prefix}entry:{entry_id}"

    def _index_key(self, namespace: str = "default") -> str:
        return f"{self._prefix}ns:{namespace}:index"

    def _model_index_key(self, model: str, namespace: str = "default") -> str:
        return f"{self._prefix}ns:{namespace}:model:{model}"

    def _keyword_index_key(self, keyword: str, namespace: str = "default") -> str:
        return f"{self._prefix}ns:{namespace}:kw:{keyword}"

    def _lock_key(self, key: str) -> str:
        return f"{self._prefix}lock:{key}"

    # ── Distributed locking ───────────────────────────────────────────

    async def acquire_lock(self, key: str, ttl: int = 30) -> bool:
        lock_key = self._lock_key(key)
        return bool(await self.client.set(lock_key, "1", nx=True, ex=ttl))

    async def release_lock(self, key: str) -> None:
        await self.client.delete(self._lock_key(key))

    # ── CRUD ──────────────────────────────────────────────────────────

    async def store(self, entry: CacheEntry) -> None:
        ns = entry.namespace or "default"
        data = {
            "id": entry.id,
            "prompt": entry.prompt,
            "response": entry.response,
            "model": entry.model,
            "namespace": ns,
            "user_id": entry.user_id,
            "keywords": json.dumps(entry.keywords),
            "created_at": entry.created_at.isoformat(),
            "expires_at": entry.expires_at.isoformat() if entry.expires_at else "",
            "tokens_saved": entry.tokens_saved,
            "embedding_json": json.dumps(entry.embedding),
        }

        pipe = self.client.pipeline()
        key = self._entry_key(entry.id)

        if entry.expires_at:
            ttl = max(int((entry.expires_at - datetime.now(timezone.utc)).total_seconds()), 1)
            pipe.setex(key, ttl, json.dumps(data))
        else:
            pipe.set(key, json.dumps(data))

        pipe.sadd(self._index_key(ns), entry.id)

        if entry.model:
            pipe.sadd(self._model_index_key(entry.model, ns), entry.id)

        for kw in entry.keywords:
            pipe.sadd(self._keyword_index_key(kw, ns), entry.id)

        await pipe.execute()

    async def get(self, entry_id: str) -> CacheEntry | None:
        raw = await self.client.get(self._entry_key(entry_id))
        if raw is None:
            return None
        return self._deserialize(raw)

    async def delete(self, entry_id: str) -> bool:
        entry = await self.get(entry_id)
        pipe = self.client.pipeline()
        pipe.delete(self._entry_key(entry_id))
        if entry:
            ns = entry.namespace or "default"
            pipe.srem(self._index_key(ns), entry_id)
            if entry.model:
                pipe.srem(self._model_index_key(entry.model, ns), entry_id)
        await pipe.execute()
        return True

    async def clear(self) -> int:
        count = await self.count()
        keys = []
        cursor = 0
        while True:
            cursor, batch = await self.client.scan(cursor, match=f"{self._prefix}*", count=500)
            keys.extend(batch)
            if cursor == 0:
                break
        if keys:
            await self.client.delete(*keys)
        return count

    async def count(self, namespace: str | None = None) -> int:
        if namespace:
            return await self.client.scard(self._index_key(namespace))
        # Count across all namespaces
        total = 0
        cursor = 0
        while True:
            cursor, keys = await self.client.scan(
                cursor, match=f"{self._prefix}ns:*:index", count=100
            )
            for k in keys:
                total += await self.client.scard(k)
            if cursor == 0:
                break
        return total

    # ── Search ────────────────────────────────────────────────────────

    async def search_by_embedding(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        model_filter: str | None = None,
        namespace: str | None = None,
    ) -> list[CacheEntry]:
        entry_ids = await self._get_candidate_ids(model_filter, namespace)
        if not entry_ids:
            return []

        pipe = self.client.pipeline()
        for eid in entry_ids:
            pipe.get(self._entry_key(eid))
        raw_results = await pipe.execute()

        candidates: list[CacheEntry] = []
        for raw in raw_results:
            if raw is not None:
                candidates.append(self._deserialize(raw))

        q_emb = np.asarray(query_embedding, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_emb))
        if q_norm == 0:
            return []

        scored: list[tuple[float, CacheEntry]] = []
        for entry in candidates:
            if not entry.embedding:
                continue
            c_emb = np.asarray(entry.embedding, dtype=np.float32)
            c_norm = float(np.linalg.norm(c_emb))
            if c_norm == 0:
                continue
            similarity = float(np.dot(q_emb, c_emb)) / (q_norm * c_norm)
            scored.append((similarity, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [entry for _, entry in scored[:top_k]]

    async def hybrid_search(
        self,
        query_embedding: list[float],
        query_text: str,
        top_k: int = 5,
        model_filter: str | None = None,
        namespace: str | None = None,
        user_id: str | None = None,
    ) -> list[CacheEntry]:
        """Hybrid search combining vector similarity, keyword, and metadata matching."""
        entry_ids = await self._get_candidate_ids(model_filter, namespace)
        if not entry_ids:
            return []

        pipe = self.client.pipeline()
        for eid in entry_ids:
            pipe.get(self._entry_key(eid))
        raw_results = await pipe.execute()

        candidates: list[CacheEntry] = []
        for raw in raw_results:
            if raw is not None:
                candidates.append(self._deserialize(raw))

        q_emb = np.asarray(query_embedding, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_emb))
        if q_norm == 0:
            return []

        query_words = set(query_text.lower().split())

        scored: list[tuple[float, CacheEntry]] = []
        for entry in candidates:
            if not entry.embedding:
                continue

            # Vector similarity
            c_emb = np.asarray(entry.embedding, dtype=np.float32)
            c_norm = float(np.linalg.norm(c_emb))
            vector_sim = float(np.dot(q_emb, c_emb)) / (q_norm * c_norm) if c_norm > 0 else 0

            # Keyword score
            entry_words = set(entry.prompt.lower().split())
            if query_words and entry_words:
                overlap = len(query_words & entry_words)
                keyword_score = overlap / max(len(query_words | entry_words), 1)
            else:
                keyword_score = 0.0

            # Metadata match
            metadata_score = 0.0
            if user_id and entry.user_id == user_id:
                metadata_score += 0.5
            if namespace and entry.namespace == namespace:
                metadata_score += 0.5

            # Weighted combination
            final = (
                vector_sim * settings.hybrid_vector_weight
                + keyword_score * settings.hybrid_keyword_weight
                + metadata_score * settings.hybrid_metadata_weight
            )
            scored.append((final, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [entry for _, entry in scored[:top_k]]

    async def _get_candidate_ids(
        self,
        model_filter: str | None = None,
        namespace: str | None = None,
    ) -> set[str]:
        ns = namespace or "default"
        if model_filter:
            raw = await self.client.smembers(self._model_index_key(model_filter, ns))
        else:
            raw = await self.client.smembers(self._index_key(ns))
        return {eid.decode() if isinstance(eid, bytes) else eid for eid in raw}

    # ── Bulk ──────────────────────────────────────────────────────────

    async def delete_by_model(self, model: str) -> int:
        total = 0
        cursor = 0
        while True:
            cursor, keys = await self.client.scan(
                cursor, match=f"{self._prefix}ns:*:model:{model}", count=100
            )
            for k in keys:
                k_str = k.decode() if isinstance(k, bytes) else k
                entry_ids = await self.client.smembers(k)
                if entry_ids:
                    pipe = self.client.pipeline()
                    index_key = k_str.replace(f":model:{model}", ":index")
                    for eid in entry_ids:
                        pipe.delete(self._entry_key(eid))
                        pipe.srem(index_key, eid)
                    pipe.delete(k)
                    await pipe.execute()
                    total += len(entry_ids)
            if cursor == 0:
                break
        return total

    async def delete_by_namespace(self, namespace: str) -> int:
        index_key = self._index_key(namespace)
        entry_ids = await self.client.smembers(index_key)
        if not entry_ids:
            return 0
        pipe = self.client.pipeline()
        for eid in entry_ids:
            pipe.delete(self._entry_key(eid))
        pipe.delete(index_key)
        # Clean up model indexes for this namespace
        cursor = 0
        while True:
            cursor, keys = await self.client.scan(
                cursor, match=f"{self._prefix}ns:{namespace}:*", count=100
            )
            for k in keys:
                pipe.delete(k)
            if cursor == 0:
                break
        await pipe.execute()
        return len(entry_ids)

    async def cleanup_expired(self) -> int:
        """Remove expired entries and clean up stale index references.

        Since Redis automatically removes expired keys but doesn't notify our
        secondary indexes, we need to periodically scan and clean up references
        to expired keys from our sets.
        """
        deleted = 0
        cursor = 0
        scan_limit = 100  # Number of index keys to scan per iteration

        # Scan all namespace indexes
        while True:
            cursor, keys = await self.client.scan(
                cursor, match=f"{self._prefix}ns:*:index", count=scan_limit
            )

            for index_key in keys:
                index_key_str = (
                    index_key.decode("utf-8")
                    if isinstance(index_key, bytes)
                    else index_key
                )
                # Get all member IDs in this index
                member_ids = await self.client.smembers(index_key_str)

                if not member_ids:
                    continue

                # Check each member for expiration
                pipe = self.client.pipeline()
                entry_keys = []
                for member_id in member_ids:
                    member_id_str = (
                        member_id.decode("utf-8")
                        if isinstance(member_id, bytes)
                        else member_id
                    )
                    entry_key = self._entry_key(member_id_str)
                    entry_keys.append((member_id_str, entry_key))
                    pipe.ttl(entry_key)

                ttls = await pipe.execute()

                # Process results
                pipe = self.client.pipeline()
                for member_id_str, entry_key in entry_keys:
                    ttl = ttls.pop(0) if ttls else -2
                    if ttl == -2:  # Key doesn't exist (expired and deleted)
                        # Clean up this member from all indexes it might belong to
                        try:
                            # Fetch the full record to know what indexes to clean
                            raw_data = await self.client.get(entry_key)
                            if raw_data:
                                data = json.loads(raw_data)
                                namespace = data.get("namespace", "default")
                                model = data.get("model")
                                keywords = json.loads(data.get("keywords", "[]"))

                                # Remove from namespace index
                                ns_index_key = self._index_key(namespace)
                                await self.client.srem(ns_index_key, member_id_str)

                                # Remove from model index if applicable
                                if model:
                                    model_index_key = self._model_index_key(model, namespace)
                                    await self.client.srem(model_index_key, member_id_str)

                                # Remove from keyword indexes
                                for kw in keywords:
                                    kw_index_key = self._keyword_index_key(kw, namespace)
                                    await self.client.srem(kw_index_key, member_id_str)
                                    deleted += 1

                        except (json.JSONDecodeError, KeyError, TypeError):
                            # Skip malformed entries
                            pass

                await pipe.execute()

            if cursor == 0:
                break

        return deleted

    # ── Helpers ───────────────────────────────────────────────────────

    def _deserialize(self, raw: bytes | str) -> CacheEntry:
        if isinstance(raw, bytes):
            raw = raw.decode()
        data = json.loads(raw)
        return CacheEntry(
            id=data["id"],
            prompt=data["prompt"],
            embedding=json.loads(data["embedding_json"]),
            response=data["response"],
            model=data.get("model", ""),
            namespace=data.get("namespace", "default"),
            user_id=data.get("user_id", ""),
            keywords=json.loads(data.get("keywords", "[]")),
            created_at=datetime.fromisoformat(data["created_at"]),
            expires_at=datetime.fromisoformat(data["expires_at"])
            if data.get("expires_at")
            else None,
            tokens_saved=data.get("tokens_saved", 0),
        )
