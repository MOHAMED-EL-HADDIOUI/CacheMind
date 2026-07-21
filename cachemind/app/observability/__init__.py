from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from opentelemetry import trace as _trace
    from opentelemetry.sdk.trace import TracerProvider as _TracerProvider


# ── Structured logging ────────────────────────────────────────────────


def setup_logging(
    level: str = "INFO",
    json_format: bool = False,
    service_name: str = "cachemind",
) -> logging.Logger:
    """Configure application logging with optional JSON output."""
    logger = logging.getLogger(service_name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()

    # Avoid duplicate propagation to root
    logger.propagate = False

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    if json_format:
        # JSON format: {"time": "...", "level": "INFO", "logger": "...", "msg": "...", ...extra}
        class JSONFormatter(logging.Formatter):
            def format(self, record: logging.LogRecord) -> str:
                import json
                from datetime import datetime, timezone

                return json.dumps({
                    "time": datetime.now(timezone.utc).isoformat(),
                    "level": record.levelname,
                    "logger": record.name,
                    "msg": record.getMessage(),
                    "module": record.module,
                    "func": record.funcName,
                    "line": record.lineno,
                    "extra": getattr(record, "extra", {}),
                }, default=str)

        handler.setFormatter(JSONFormatter())
    else:
        # Human-readable format
        handler.setFormatter(logging.Formatter(
            "%(asctime)s │ %(levelname)-8s │ %(name)-20s │ %(message)s",
            datefmt="%H:%M:%S",
        ))

    logger.addHandler(handler)
    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the given name, child of 'cachemind'."""
    return logging.getLogger(f"cachemind.{name}")


# ── OpenTelemetry tracing ─────────────────────────────────────────────


class TracingManager:
    """OpenTelemetry tracing integration."""

    def __init__(self) -> None:
        self._tracer: trace.Tracer | None = None
        self._provider: TracerProvider | None = None

    def setup(self, service_name: str = "cachemind", enable_console: bool = False) -> None:
        self._provider = TracerProvider()
        if enable_console:
            from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
            self._provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
        from opentelemetry import trace
        trace.set_tracer_provider(self._provider)
        self._tracer = trace.get_tracer(service_name)

    @property
    def tracer(self) -> trace.Tracer:
        if self._tracer is None:
            self.setup()
        return self._tracer

    @asynccontextmanager
    async def span(self, name: str, attributes: dict | None = None):
        with self.tracer.start_as_current_span(name) as s:
            if attributes:
                for k, v in attributes.items():
                    s.set_attribute(k, str(v))
            yield s

    def shutdown(self) -> None:
        if self._provider:
            self._provider.shutdown()


tracing = TracingManager()