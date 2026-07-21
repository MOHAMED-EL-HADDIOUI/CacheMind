from __future__ import annotations

import asyncio
import pytest

from opentelemetry.sdk.trace import TracerProvider

from app.observability import TracingManager


class TestObservability:
    def test_tracing_setup(self):
        tm = TracingManager()
        tm.setup(service_name="test", enable_console=False)
        assert tm._tracer = tm._tracer is not None
        tm.shutdown()

    def test_tracing_span(self):
        tm = TracingManager()
        tm.setup(service_name="test", enable_console=False)

        async def run():
            async with tm.span("test-span", {"key": "value"}):
                pass

        asyncio.run(run())
        tm.shutdown()