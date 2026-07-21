from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from typing import Any

import redis.asyncio as redis

from app.config import settings
from app.models.schemas import RequestLog
from app.observability import get_logger

logger = get_logger("analytics")


class AnalyticsStore:
    """Redis-backed analytics store with in-memory fallback.

    When Redis is unavailable (e.g. during tests), falls back to an
    in-memory list that is lost on restart but never blocks the caller.
    """

    def __init__(self, redis_url: str | None = None) -> None:
        self.redis_url = redis_url or settings.redis_url
        self._client: redis.Redis | None = None
        self._is_connected = False
        self._key_prefix = "analytics"
        # In-memory fallback
        self._fallback_logs: list[dict] = []

    async def connect(self) -> None:
        try:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
            await self._client.ping()
            self._is_connected = True
            logger.info("analytics_redis_connected")
        except (ConnectionError, OSError, ValueError) as e:
            logger.warning("analytics_redis_unavailable", extra={"error": str(e)})

    async def disconnect(self) -> None:
        if self._client:
            try:
                await self._client.aclose()
            except Exception:
                pass
            self._client = None
            self._is_connected = False

    @property
    def client(self) -> redis.Redis:
        assert self._client is not None, "Call connect() first"
        return self._client

    def _logs_key(self) -> str:
        return f"{self._key_prefix}:requests"

    async def log_request(self, entry: RequestLog) -> None:
        """Log a single request."""
        serialized = json.dumps(entry.model_dump(), default=str)

        if self._is_connected:
            try:
                key = self._logs_key()
                await self.client.lpush(key, serialized)
                await self.client.ltrim(key, 0, 9999)
                return
            except Exception as e:
                logger.warning("analytics_write_failed", extra={"error": str(e)})

        # Fallback to in-memory
        try:
            self._fallback_logs.append(json.loads(serialized))
        except (json.JSONDecodeError, TypeError):
            self._fallback_logs.append({"request_id": "unknown"})

        # Trim fallback to 10K entries
        if len(self._fallback_logs) > 10000:
            self._fallback_logs = self._fallback_logs[-9999:]

    async def get_summary(
        self,
        since: datetime | None = None,
        model: str | None = None,
    ) -> dict:
        """Compute aggregate analytics."""
        logs = await self._get_logs(since, model)

        if not logs:
            return {
                "total_requests": 0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0,
                "total_savings_usd": 0,
                "hit_rate": 0,
                "avg_latency_ms": 0,
            }

        total = len(logs)
        hits = sum(1 for log in logs if log.get("cache_status") == "hit")
        return {
            "total_requests": total,
            "total_input_tokens": sum(log.get("input_tokens", 0) for log in logs),
            "total_output_tokens": sum(log.get("output_tokens", 0) for log in logs),
            "total_cost_usd": round(sum(log.get("cost_saved", 0) for log in logs), 4),
            "total_savings_usd": round(
                sum(log.get("cost_saved", 0) for log in logs if log.get("cache_status") == "hit"), 4
            ),
            "hit_rate": round(hits / total * 100, 1) if total else 0,
            "avg_latency_ms": round(sum(log.get("latency_ms", 0) for log in logs) / total, 1) if total else 0,
        }

    async def get_recent_logs(self, limit: int = 100) -> list[dict]:
        """Get recent log entries."""
        logs = await self._get_logs()
        return logs[-limit:]

    async def get_top_prompts(self, limit: int = 10) -> list[dict]:
        """Get most frequent request IDs."""
        logs = await self._get_logs()
        counts: Counter = Counter()
        for log in logs:
            rid = log.get("request_id")
            if rid:
                counts[rid] += 1
        return [{"request_id": k, "count": v} for k, v in counts.most_common(limit)]

    async def clear(self) -> int:
        """Clear all analytics logs."""
        count = len(self._fallback_logs)
        self._fallback_logs.clear()

        if self._is_connected:
            try:
                key = self._logs_key()
                result = await self.client.delete(key)
                count = max(count, result)
            except Exception:
                pass

        return count

    async def _get_logs(
        self,
        since: datetime | None = None,
        model: str | None = None,
    ) -> list[dict]:
        """Get raw logs from Redis or fallback."""
        all_logs: list[dict] = []

        # Try Redis first
        if self._is_connected:
            try:
                raw_logs = await self.client.lrange(self._logs_key(), 0, -1)
                for raw in raw_logs:
                    try:
                        log = json.loads(raw) if isinstance(raw, str) else json.loads(raw.decode())
                        all_logs.append(log)
                    except (json.JSONDecodeError, KeyError, TypeError):
                        continue
            except Exception as e:
                logger.warning("analytics_read_failed", extra={"error": str(e)})

        # Merge with fallback
        all_logs.extend(self._fallback_logs)

        # Deduplicate by request_id (keep the last occurrence)
        seen: set[str] = set()
        deduped = []
        for log in reversed(all_logs):
            rid = log.get("request_id", "")
            if rid and rid in seen:
                continue
            if rid:
                seen.add(rid)
            deduped.append(log)
        deduped.reverse()

        # Apply filters
        result = []
        for log in deduped:
            if since:
                log_time = log.get("created_at")
                if log_time:
                    try:
                        log_dt = datetime.fromisoformat(log_time)
                        if log_dt < since:
                            continue
                    except (ValueError, TypeError):
                        pass
            if model and log.get("model") != model:
                continue
            result.append(log)

        return result


analytics_store = AnalyticsStore()