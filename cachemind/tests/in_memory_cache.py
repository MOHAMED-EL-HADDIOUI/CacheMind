from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from app.cache.base import BaseCache
from app.models.schemas import CacheEntry


class InMemoryCache(BaseCache):
    """Simple in-memory cache implementation for testing.

    Mimics the RedisCache interface but uses Python dictionaries and lists.
    Not persistent, not thread-safe, but sufficient for test isolation.
    """

    def __init__(self) -> None:
        # Main storage: entry_id -> entry data (as dict for JSON serialization)
        self._data: Dict[str, Dict] = {}
        # Indexes: namespace -> set of entry_ids
        self._namespace_index: Dict[str, Set[str]] = {}
        # Model indexes: (model, namespace) -> set of entry_ids
        self._model_index: Dict[Tuple[str, str], Set[str]] = {}
        # Keyword indexes: (keyword, namespace) -> set of entry_ids
        self._keyword_index: Dict[Tuple[str, str], Set[str]] = {}
        # For expiry tracking: entry_id -> expiry datetime
        self._expiry: Dict[str, datetime] = {}

    async def connect(self) -> None:
        # No-op for in-memory
        pass

    async def disconnect(self) -> None:
        # No-op for in-memory
        pass

    # ── CRUD ────────────────────────────────────────────────────────

    async def store(self, entry: CacheEntry) -> None:
        ns = entry.namespace or "default"
        data = {
            "id": entry.id,
            "prompt": entry.prompt,
            "response": entry.response,
            "model": entry.model,
            "namespace": ns,
            "user_id": entry.user_id,
            "keywords": entry.keywords,
            "created_at": entry.created_at.isoformat(),
            "expires_at": entry.expires_at.isoformat() if entry.expires_at else "",
            "tokens_saved": entry.tokens_saved,
            "embedding": entry.embedding,  # store as list, not JSON string
        }
        self._data[entry.id] = data

        # Update indexes
        self._namespace_index.setdefault(ns, set()).add(entry.id)
        if entry.model:
            self._model_index.setdefault((entry.model, ns), set()).add(entry.id)
        for kw in entry.keywords:
            self._keyword_index.setdefault((kw, ns), set()).add(entry.id)

        # Track expiry
        if entry.expires_at:
            self._expiry[entry.id] = entry.expires_at

    async def get(self, entry_id: str) -> Optional[CacheEntry]:
        data = self._data.get(entry_id)
        if not data:
            return None

        # Check expiry
        expiry_str = data.get("expires_at")
        if expiry_str:
            expiry = datetime.fromisoformat(expiry_str)
            if expiry < datetime.now(timezone.utc):
                await self.delete(entry_id)
                return None

        return CacheEntry(
            id=data["id"],
            prompt=data["prompt"],
            response=data["response"],
            model=data["model"],
            namespace=data["namespace"],
            user_id=data["user_id"],
            keywords=data["keywords"],
            created_at=datetime.fromisoformat(data["created_at"]),
            expires_at=datetime.fromisoformat(data["expires_at"]) if data["expires_at"] else None,
            tokens_saved=data["tokens_saved"],
            embedding=data["embedding"],
        )

    async def delete(self, entry_id: str) -> bool:
        if entry_id not in self._data:
            return False

        data = self._data.pop(entry_id)
        ns = data["namespace"]
        model = data["model"]
        keywords = data["keywords"]

        # Remove from indexes
        self._namespace_index[ns].discard(entry_id)
        if not self._namespace_index[ns]:
            del self._namespace_index[ns]

        if model:
            self._model_index.pop((model, ns), None)
        for kw in keywords:
            self._keyword_index.pop((kw, ns), None)

        self._expiry.pop(entry_id, None)
        return True

    async def clear(self) -> int:
        count = len(self._data)
        self._data.clear()
        self._namespace_index.clear()
        self._model_index.clear()
        self._keyword_index.clear()
        self._expiry.clear()
        return count

    async def count(self, namespace: Optional[str] = None) -> int:
        if namespace:
            return len(self._namespace_index.get(namespace, set()))
        return len(self._data)

    # ── Search ────────────────────────────────────────────────────────

    async def search_by_embedding(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        model_filter: Optional[str] = None,
        namespace: Optional[str] = None,
    ) -> List[CacheEntry]:
        # Filter by model and namespace first
        candidate_ids = await self._get_candidate_ids(model_filter, namespace)
        if not candidate_ids:
            return []

        # Compute similarities
        scored: List[Tuple[float, CacheEntry]] = []
        q_emb = np.array(query_embedding, dtype=np.float32)
        q_norm = np.linalg.norm(q_emb)
        if q_norm == 0:
            return []

        for entry_id in candidate_ids:
            data = self._data.get(entry_id)
            if not data:
                continue
            emb = np.array(data["embedding"], dtype=np.float32)
            emb_norm = np.linalg.norm(emb)
            if emb_norm == 0:
                continue
            similarity = np.dot(q_emb, emb) / (q_norm * emb_norm)
            entry = CacheEntry(
                id=data["id"],
                prompt=data["prompt"],
                response=data["response"],
                model=data["model"],
                namespace=data["namespace"],
                user_id=data["user_id"],
                keywords=data["keywords"],
                created_at=datetime.fromisoformat(data["created_at"]),
                expires_at=datetime.fromisoformat(data["expires_at"]) if data["expires_at"] else None,
                tokens_saved=data["tokens_saved"],
                embedding=data["embedding"],
            )
            scored.append((similarity, entry))

        # Sort by similarity descending
        scored.sort(key=lambda x: x[0], reverse=True)
        return [entry for _, entry in scored[:top_k]]

    async def _get_candidate_ids(
        self,
        model_filter: Optional[str] = None,
        namespace: Optional[str] = None,
    ) -> Set[str]:
        if namespace:
            # Start with the namespace index
            candidates = self._namespace_index.get(namespace, set()).copy()
        else:
            # Start with all entries
            candidates = set(self._data.keys())

        if model_filter:
            # Intersect with model index
            model_candidates = set()
            for (model, ns), ids in self._model_index.items():
                if model == model_filter and (namespace is None or ns == namespace):
                    model_candidates.update(ids)
            candidates &= model_candidates

        return candidates

    async def hybrid_search(
        self,
        query_embedding: List[float],
        query_text: str,
        top_k: int = 5,
        model_filter: Optional[str] = None,
        namespace: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[CacheEntry]:
        # Get candidates from search_by_embedding (which already filters by model/namespace)
        candidates = await self.search_by_embedding(
            query_embedding, top_k * 2, model_filter, namespace
        )
        if not candidates:
            return []

        q_emb = np.array(query_embedding, dtype=np.float32)
        q_norm = np.linalg.norm(q_emb)
        if q_norm == 0:
            return candidates[:top_k]

        query_words = set(query_text.lower().split())
        scored: List[Tuple[float, CacheEntry]] = []
        for entry in candidates:
            if not entry.embedding:
                scored.append((0.0, entry))
                continue

            c_emb = np.array(entry.embedding, dtype=np.float32)
            c_norm = np.linalg.norm(c_emb)
            vector_sim = np.dot(q_emb, c_emb) / (q_norm * c_norm) if c_norm > 0 else 0.0

            entry_words = set(entry.prompt.lower().split())
            keyword_score = (
                len(query_words & entry_words) / max(len(query_words | entry_words), 1)
                if query_words and entry_words
                else 0.0
            )

            metadata_score = 0.0
            if user_id and entry.user_id == user_id:
                metadata_score += 0.5
            if namespace and entry.namespace == namespace:
                metadata_score += 0.5

            final = (
                vector_sim * 0.7
                + keyword_score * 0.2
                + metadata_score * 0.1
            )
            scored.append((final, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [entry for _, entry in scored[:top_k]]

    async def delete_by_model(self, model: str) -> int:
        to_delete = set()
        for (m, ns), ids in self._model_index.items():
            if m == model:
                to_delete.update(ids)

        count = 0
        for entry_id in to_delete:
            if await self.delete(entry_id):
                count += 1
        return count

    async def delete_by_namespace(self, namespace: str) -> int:
        to_delete = self._namespace_index.get(namespace, set()).copy()
        count = 0
        for entry_id in to_delete:
            if await self.delete(entry_id):
                count += 1
        # Also clean up model and keyword indexes for this namespace
        keys_to_del = []
        for (m, ns), ids in self._model_index.items():
            if ns == namespace:
                keys_to_del.append((m, ns))
        for key in keys_to_del:
            self._model_index.pop(key, None)

        keys_to_del = []
        for (kw, ns), ids in self._keyword_index.items():
            if ns == namespace:
                keys_to_del.append((kw, ns))
        for key in keys_to_del:
            self._keyword_index.pop(key, None)

        return count

    async def cleanup_expired(self) -> int:
        now = datetime.now(timezone.utc)
        expired_ids = [
            eid for eid, expiry in self._expiry.items()
            if expiry < now
        ]
        count = 0
        for entry_id in expired_ids:
            if await self.delete(entry_id):
                count += 1
        return count
