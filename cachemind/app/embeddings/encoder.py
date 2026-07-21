from __future__ import annotations

import threading

import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings


class EmbeddingEncoder:
    """Thread-safe thin wrapper around sentence-transformers for embedding generation."""

    # Approximate: 1 token ≈ 4 chars for English text with MiniLM
    _MAX_CHARS = 2000

    def __init__(self, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.embedding_model
        self._model: SentenceTransformer | None = None
        self._init_lock = threading.Lock()

    def ensure_initialized(self) -> None:
        """Eagerly load the model. Call once during app startup."""
        if self._model is None:
            with self._init_lock:
                if self._model is None:
                    self._model = SentenceTransformer(self._model_name)

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self.ensure_initialized()
        assert self._model is not None
        return self._model

    def _truncate(self, text: str) -> str:
        """Truncate text to approximate token limit of MiniLM (512 tokens)."""
        if not text:
            return text
        if len(text) > self._MAX_CHARS:
            return text[:self._MAX_CHARS]
        return text

    def encode(self, text: str) -> list[float]:
        """Return a dense embedding vector for *text*."""
        if not text:
            return [0.0] * settings.embedding_dimension
        truncated = self._truncate(text)
        embedding = self.model.encode(truncated, normalize_embeddings=True)
        return embedding.tolist()

    def encode_batch(self, texts: list[str]) -> list[list[float]]:
        texts = [self._truncate(t) for t in texts if t]
        if not texts:
            return []
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    @staticmethod
    def cosine_similarity(a: list[float], b: list[float]) -> float:
        a_arr = np.asarray(a, dtype=np.float32)
        b_arr = np.asarray(b, dtype=np.float32)
        dot = float(np.dot(a_arr, b_arr))
        norm_a = float(np.linalg.norm(a_arr))
        norm_b = float(np.linalg.norm(b_arr))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)


encoder = EmbeddingEncoder()