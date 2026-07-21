from __future__ import annotations

import pytest

from app.analytics import analytics_store
from app.models.schemas import RequestLog


class TestAnalyticsStore:
    @pytest.mark.asyncio
    async def test_log_and_summary(self):
        await analytics_store.clear()
        await analytics_store.log_request(RequestLog(
            request_id="req-1", model="gpt-4", input_tokens=100,
            output_tokens=50, latency_ms=200, cache_status="miss",
        ))
        await analytics_store.log_request(RequestLog(
            request_id="req-2", model="gpt-4", input_tokens=80,
            output_tokens=40, latency_ms=50, cache_status="hit",
        ))
        summary = await analytics_store.get_summary()
        assert summary["total_requests"] == 2
        assert summary["hit_rate"] == 50.0
        await analytics_store.clear()

    @pytest.mark.asyncio
    async def test_log_with_model_filter(self):
        await analytics_store.clear()
        await analytics_store.log_request(RequestLog(
            request_id="r1", model="gpt-4", cache_status="miss",
        ))
        await analytics_store.log_request(RequestLog(
            request_id="r2", model="gpt-3.5", cache_status="hit",
        ))
        summary = await analytics_store.get_summary(model="gpt-4")
        assert summary["total_requests"] == 1
        await analytics_store.clear()

    @pytest.mark.asyncio
    async def test_get_recent_logs(self):
        await analytics_store.clear()
        await analytics_store.log_request(RequestLog(request_id="log-1"))
        logs = await analytics_store.get_recent_logs(limit=10)
        assert len(logs) >= 1
        await analytics_store.clear()
