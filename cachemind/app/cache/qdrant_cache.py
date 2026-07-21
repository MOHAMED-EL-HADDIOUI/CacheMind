from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointIdsList,
    PointStruct,
    VectorParams,
)

from app.cache.base import BaseCache
from app.config import settings
from app.models.schemas import CacheEntry
from app.observability import get_logger

logger = get_logger("qdrant_cache")


class QdrantCache(BaseCache):
    """Qdrant-backed semantic cache with hybrid search and namespace support."""

    def __init__(self, url: str | None = None, collection: str | None = None) -> None:
        self._url = url or settings.qdrant_url
        self._collection = collection or settings.qdrant_collection
        self._client: AsyncQdrantClient | None = None
        self._locks: dict[str, float] = {}

    @property
    def client(self) -> AsyncQdrantClient:
        assert self._client is not None, "Call connect() first"
        return self._client

    async def connect(self) -> None:
        self._client = AsyncQdrantClient(url=self._url)
        collections = [c.name for c in (await self._client.get_collections()).collections]
        if self._collection not in collections:
            await self._client.create_collection(
                collection_name=self._collection,
                vectors_config=VectorParams(
                    size=settings.embedding_dimension,
                    distance=Distance.COSINE,
                ),
            )
            logger.info("qdrant_collection_created", extra={"collection": self._collection})

    async def disconnect(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None

    # ── Distributed locking ───────────────────────────────────────────

    async def acquire_lock(self, key: str, ttl: int = 30) -> bool:
        import time

        now = time.time()
        if key in self._locks and self._locks[key] > now:
            return False
        self._locks[key] = now + ttl
        return True

    async def release_lock(self, key: str) -> None:
        self._locks.pop(key, None)

    # ── CRUD ──────────────────────────────────────────────────────────

    async def store(self, entry: CacheEntry) -> None:
        ns = entry.namespace or "default"
        await self.client.upsert(
            collection_name=self._collection,
            points=[
                PointStruct(
                    id=entry.id,
                    vector=entry.embedding,
                    payload={
                        "prompt": entry.prompt,
                        "response": entry.response,
                        "model": entry.model,
                        "namespace": ns,
                        "user_id": entry.user_id,
                        "keywords": json.dumps(entry.keywords),
                        "created_at": entry.created_at.isoformat(),
                        "expires_at": entry.expires_at.isoformat() if entry.expires_at else "",
                        "tokens_saved": entry.tokens_saved,
                    },
                )
            ],
        )

    async def get(self, entry_id: str) -> CacheEntry | None:
        results = await self.client.retrieve(
            collection_name=self._collection,
            ids=[entry_id],
        )
        if not results:
            return None
        return self._point_to_entry(results[0])

    async def delete(self, entry_id: str) -> bool:
        await self.client.delete(
            collection_name=self._collection,
            points_selector=[entry_id],
        )
        return True

    async def clear(self) -> int:
        count = await self.count()
        await self.client.delete_collection(self._collection)
        await self.client.create_collection(
            collection_name=self._collection,
            vectors_config=VectorParams(
                size=settings.embedding_dimension,
                distance=Distance.COSINE,
            ),
        )
        return count

    async def count(self, namespace: str | None = None) -> int:
        if namespace:
            results = await self.client.query_points(
                collection_name=self._collection,
                query=[0.0] * settings.embedding_dimension,
                query_filter=Filter(
                    must=[FieldCondition(key="namespace", match=MatchValue(value=namespace))]
                ),
                limit=10000,
            )
            return len(results.points)
        result = await self.client.count(collection_name=self._collection)
        return result.count

    # ── Search ────────────────────────────────────────────────────────

    async def search_by_embedding(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        model_filter: str | None = None,
        namespace: str | None = None,
    ) -> list[CacheEntry]:
        conditions = []
        if model_filter:
            conditions.append(FieldCondition(key="model", match=MatchValue(value=model_filter)))
        if namespace:
            conditions.append(FieldCondition(key="namespace", match=MatchValue(value=namespace)))

        query_filter = Filter(must=conditions) if conditions else None

        results = await self.client.query_points(
            collection_name=self._collection,
            query=query_embedding,
            query_filter=query_filter,
            limit=top_k,
        )

        entries = []
        for point in results.points:
            payload = point.payload or {}
            expires_str = payload.get("expires_at", "")
            if expires_str:
                expires = datetime.fromisoformat(expires_str)
                if expires < datetime.now(timezone.utc):
                    continue
            entries.append(self._point_to_entry(point))

        return entries

    async def hybrid_search(
        self,
        query_embedding: list[float],
        query_text: str,
        top_k: int = 5,
        model_filter: str | None = None,
        namespace: str | None = None,
        user_id: str | None = None,
    ) -> list[CacheEntry]:
        conditions = []
        if model_filter:
            conditions.append(FieldCondition(key="model", match=MatchValue(value=model_filter)))
        if namespace:
            conditions.append(FieldCondition(key="namespace", match=MatchValue(value=namespace)))

        query_filter = Filter(must=conditions) if conditions else None

        results = await self.client.query_points(
            collection_name=self._collection,
            query=query_embedding,
            query_filter=query_filter,
            limit=top_k * 2,
        )

        entries = []
        for point in results.points:
            payload = point.payload or {}
            expires_str = payload.get("expires_at", "")
            if expires_str:
                expires = datetime.fromisoformat(expires_str)
                if expires < datetime.now(timezone.utc):
                    continue
            entries.append(self._point_to_entry(point))

        # Re-rank with hybrid scoring
        q_emb = np.asarray(query_embedding, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_emb))
        if q_norm == 0:
            return entries[:top_k]

        query_words = set(query_text.lower().split())
        scored = []
        for entry in entries:
            if not entry.embedding:
                scored.append((0.0, entry))
                continue

            c_emb = np.asarray(entry.embedding, dtype=np.float32)
            c_norm = float(np.linalg.norm(c_emb))
            vector_sim = float(np.dot(q_emb, c_emb)) / (q_norm * c_norm) if c_norm > 0 else 0

            entry_words = set(entry.prompt.lower().split())
            keyword_score = (
                len(query_words & entry_words) / max(len(query_words | entry_words), 1)
                if query_words and entry_words
                else 0
            )

            metadata_score = 0.0
            if user_id and entry.user_id == user_id:
                metadata_score += 0.5
            if namespace and entry.namespace == namespace:
                metadata_score += 0.5

            final = (
                vector_sim * settings.hybrid_vector_weight
                + keyword_score * settings.hybrid_keyword_weight
                + metadata_score * settings.hybrid_metadata_weight
            )
            scored.append((final, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [entry for _, entry in scored[:top_k]]

    # ── Bulk ──────────────────────────────────────────────────────────

    async def delete_by_model(self, model: str) -> int:
        results = await self.client.query_points(
            collection_name=self._collection,
            query=[0.0] * settings.embedding_dimension,
            query_filter=Filter(must=[FieldCondition(key="model", match=MatchValue(value=model))]),
            limit=10000,
        )
        ids = [str(p.id) for p in results.points]
        if ids:
            await self.client.delete(
                collection_name=self._collection,
                points_selector=PointIdsList(points=ids),
            )
        return len(ids)

    async def delete_by_namespace(self, namespace: str) -> int:
        results = await self.client.query_points(
            collection_name=self._collection,
            query=[0.0] * settings.embedding_dimension,
            query_filter=Filter(
                must=[FieldCondition(key="namespace", match=MatchValue(value=namespace))]
            ),
            limit=10000,
        )
        ids = [str(p.id) for p in results.points]
        if ids:
            await self.client.delete(
                collection_name=self._collection,
                points_selector=PointIdsList(points=ids),
            )
        return len(ids)

    async def cleanup_expired(self) -> int:
        all_points = await self.client.query_points(
            collection_name=self._collection,
            query=[0.0] * settings.embedding_dimension,
            limit=10000,
        )
        expired_ids = []
        for point in all_points.points:
            payload = point.payload or {}
            expires_str = payload.get("expires_at", "")
            if expires_str:
                expires = datetime.fromisoformat(expires_str)
                if expires < datetime.now(timezone.utc):
                    expired_ids.append(str(point.id))
        if expired_ids:
            await self.client.delete(
                collection_name=self._collection,
                points_selector=PointIdsList(points=expired_ids),
            )
        return len(expired_ids)

    # ── Helpers ───────────────────────────────────────────────────────

    def _point_to_entry(self, point) -> CacheEntry:
        payload = point.payload or {}
        expires_str = payload.get("expires_at", "")
        return CacheEntry(
            id=str(point.id),
            prompt=payload.get("prompt", ""),
            embedding=[],
            response=payload.get("response", ""),
            model=payload.get("model", ""),
            namespace=payload.get("namespace", "default"),
            user_id=payload.get("user_id", ""),
            keywords=json.loads(payload.get("keywords", "[]")),
            created_at=datetime.fromisoformat(
                payload.get("created_at", datetime.now(timezone.utc).isoformat())
            ),
            expires_at=datetime.fromisoformat(expires_str) if expires_str else None,
            tokens_saved=payload.get("tokens_saved", 0),
        )