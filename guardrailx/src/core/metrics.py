from __future__ import annotations

import time
from collections import defaultdict

from prometheus_client import Counter, Histogram, Gauge

from src.models.schemas import AttackType, RiskLevel


class MetricsCollector:
    def __init__(self) -> None:
        self._total = 0
        self._blocked = 0
        self._attack_counts: dict[str, int] = defaultdict(int)
        self._risk_counts: dict[str, int] = defaultdict(int)
        self._latencies: list[float] = []

        self.blocks_total = Counter("guardrail_blocks_total", "Total blocked requests")
        self.requests_total = Counter("guardrail_requests_total", "Total requests scanned")
        self.risk_score = Histogram("guardrail_risk_score", "Risk score distribution",
                                     buckets=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        self.latency = Histogram("guardrail_latency_seconds", "Scan latency in seconds",
                                  buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5])
        self.attack_types = Counter("guardrail_attack_types_total", "Attacks by type",
                                     ["attack_type"])

    def inc_request(self) -> None:
        self._total += 1
        self.requests_total.inc()

    def inc_blocked(self, attack_type: str = "unknown") -> None:
        self._blocked += 1
        self._attack_counts[attack_type] += 1
        self.blocks_total.inc()
        self.attack_types.labels(attack_type=attack_type).inc()

    def record_risk(self, score: float, risk: str) -> None:
        self._risk_counts[risk] += 1
        self.risk_score.observe(score)

    def record_latency(self, seconds: float) -> None:
        self._latencies.append(seconds)
        if len(self._latencies) > 1000:
            self._latencies = self._latencies[-1000:]
        self.latency.observe(seconds)

    @property
    def total_requests(self) -> int:
        return self._total

    @property
    def blocked_requests(self) -> int:
        return self._blocked

    @property
    def block_rate(self) -> float:
        return (self._blocked / self._total * 100) if self._total else 0

    @property
    def avg_latency_ms(self) -> float:
        return (sum(self._latencies) / len(self._latencies) * 1000) if self._latencies else 0

    def get_attack_breakdown(self) -> dict[str, int]:
        return dict(self._attack_counts)

    def get_risk_distribution(self) -> dict[str, int]:
        return dict(self._risk_counts)


metrics = MetricsCollector()
