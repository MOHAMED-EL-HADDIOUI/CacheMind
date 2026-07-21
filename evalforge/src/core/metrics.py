from __future__ import annotations

import time
from typing import Any

from prometheus_client import Counter, Histogram, generate_latest


class MetricsCollector:
    """Prometheus metrics for EvalForge."""

    def __init__(self):
        self._evaluations = Counter("evalforge_evaluations_total", "Total evaluations", ["model", "dataset", "status"])
        self._requests = Counter("evalforge_api_requests_total", "Total API requests", ["method", "endpoint", "status"])
        self._latency = Histogram("evalforge_latency_seconds", "Request latency", ["operation"])
        self._items = Counter("evalforge_items_evaluated_total", "Items evaluated", ["model", "task_type"])
        self._tokens = Counter("evalforge_tokens_total", "Tokens used", ["model"])
        self._cost = Counter("evalforge_cost_usd_total", "Cost in USD", ["model"])

    def record_evaluation(self, model: str, dataset: str, status: str) -> None:
        self._evaluations.labels(model=model, dataset=dataset, status=status).inc()

    def record_request(self, method: str, endpoint: str, status: str) -> None:
        self._requests.labels(method=method, endpoint=endpoint, status=status).inc()

    def record_latency(self, operation: str, duration: float) -> None:
        self._latency.labels(operation=operation).observe(duration)

    def record_item(self, model: str, task_type: str) -> None:
        self._items.labels(model=model, task_type=task_type).inc()

    def record_tokens(self, model: str, count: int) -> None:
        self._tokens.labels(model=model).inc(count)

    def record_cost(self, model: str, cost: float) -> None:
        self._cost.labels(model=model).inc(cost)

    def get_metrics(self) -> str:
        return generate_latest().decode()

    def get_summary(self) -> dict[str, Any]:
        return {
            "evaluations": self._evaluations._value.get(),
            "requests": self._requests._value.get(),
        }
