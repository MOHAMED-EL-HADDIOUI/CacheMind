from __future__ import annotations

import time
import threading
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from enum import Enum

from prometheus_client import Counter, Histogram, Gauge, Summary

from app.config import settings
from app.observability import get_logger

logger = get_logger("metrics")


class AlertLevel(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class AlertRule:
    name: str
    condition: callable  # Function that returns True when alert should trigger
    level: AlertLevel
    message: str
    cooldown_seconds: int = 300  # 5 minutes default cooldown
    last_triggered: float = 0.0


@dataclass
class MetricPoint:
    timestamp: float
    value: float


class EnhancedMetricsCollector:
    """Enhanced Prometheus metrics collector with drift detection and alerting."""

    def __init__(self) -> None:
        # Basic counters (existing)
        self._total_requests = 0
        self._cache_hits = 0
        self._cache_misses = 0
        self._tokens_saved = 0
        self._similarity_scores: List[float] = []

        # Time-series data for drift detection (keep last 1000 points)
        self._request_latency_history: deque[MetricPoint] = deque(maxlen=1000)
        self._cache_hit_rate_history: deque[MetricPoint] = deque(maxlen=1000)
        self._embedding_latency_history: deque[MetricPoint] = deque(maxlen=1000)
        self._provider_error_rates: Dict[str, deque[MetricPoint]] = defaultdict(
            lambda: deque(maxlen=1000)
        )
        self._routing_efficiency_history: deque[MetricPoint] = deque(maxlen=1000)

        # Prometheus metrics
        self.requests_total = Counter(
            "cachemind_requests_total",
            "Total requests handled by CacheMind",
        )
        self.cache_hits_total = Counter(
            "cachemind_cache_hits_total",
            "Total cache hits",
        )
        self.cache_misses_total = Counter(
            "cachemind_cache_misses_total",
            "Total cache misses",
        )
        self.tokens_saved_total = Counter(
            "cachemind_tokens_saved_total",
            "Total tokens saved via caching",
        )
        self.similarity_score = Histogram(
            "cachemind_similarity_score",
            "Distribution of similarity scores for cache hits",
            buckets=[0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.87, 0.9, 0.95, 1.0],
        )

        # Latency metrics
        self.request_latency = Histogram(
            "cachemind_request_latency_seconds",
            "Request latency in seconds",
            buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
        )
        self.cache_hit_latency = Histogram(
            "cachemind_cache_hit_latency_seconds",
            "Cache hit latency in seconds",
            buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
        )
        self.cache_miss_latency = Histogram(
            "cachemind_cache_miss_latency_seconds",
            "Cache miss latency in seconds",
            buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
        )
        self.embedding_latency = Histogram(
            "cachemind_embedding_latency_seconds",
            "Embedding generation latency in seconds",
            buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
        )
        self.llm_latency = Histogram(
            "cachemind_llm_latency_seconds",
            "LLM inference latency in seconds",
            buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 20.0, 30.0, 60.0],
        )

        # Gauges for current values
        self.cache_hit_rate_gauge = Gauge(
            "cachemind_cache_hit_rate",
            "Current cache hit rate percentage",
        )
        self.cache_effectiveness_gauge = Gauge(
            "cachemind_cache_effectiveness",
            "Cache effectiveness (hit rate * avg similarity)",
        )
        self.routing_efficiency_gauge = Gauge(
            "cachemind_routing_efficiency",
            "Routing efficiency (cost savings vs baseline)",
        )
        self.active_alerts_gauge = Gauge(
            "cachemind_active_alerts",
            "Number of active alerts",
        )

        # Error tracking
        self.provider_errors = Counter(
            "cachemind_provider_errors_total",
            "Total provider errors",
            ["provider", "error_type"],
        )
        self.provider_requests = Counter(
            "cachemind_provider_requests_total",
            "Total requests to providers",
            ["provider"],
        )

        # Alerting system
        self._alert_rules: List[AlertRule] = []
        self._active_alerts: Dict[str, AlertRule] = {}
        self._alert_callbacks: List[Callable[[AlertRule, bool], None]] = []

        self._setup_default_alert_rules()

        # Background thread for drift detection
        self._drift_detection_thread = threading.Thread(
            target=self._drift_detection_loop, daemon=True
        )
        self._drift_detection_thread.start()

    # ── Increments ────────────────────────────────────────────────────

    def inc_total_requests(self) -> None:
        self._total_requests += 1
        self.requests_total.inc()

    def inc_cache_hit(self) -> None:
        self._cache_hits += 1
        self.cache_hits_total.inc()

    def inc_cache_miss(self) -> None:
        self._cache_misses += 1
        self.cache_misses_total.inc()

    def record_tokens_saved(self, tokens: int) -> None:
        self._tokens_saved += tokens
        self.tokens_saved_total.inc(tokens)

    def record_similarity(self, score: float) -> None:
        self._similarity_scores.append(score)
        self.similarity_score.observe(score)

    def record_request_latency(self, latency_seconds: float) -> None:
        self.request_latency.observe(latency_seconds)
        self._request_latency_history.append(
            MetricPoint(time.time(), latency_seconds)
        )

    def record_cache_hit_latency(self, latency_seconds: float) -> None:
        self.cache_hit_latency.observe(latency_seconds)

    def record_cache_miss_latency(self, latency_seconds: float) -> None:
        self.cache_miss_latency.observe(latency_seconds)

    def record_embedding_latency(self, latency_seconds: float) -> None:
        self.embedding_latency.observe(latency_seconds)
        self._embedding_latency_history.append(
            MetricPoint(time.time(), latency_seconds)
        )

    def record_llm_latency(self, latency_seconds: float) -> None:
        self.llm_latency.observe(latency_seconds)

    def record_provider_request(self, provider: str) -> None:
        self.provider_requests.labels(provider=provider).inc()

    def record_provider_error(self, provider: str, error_type: str) -> None:
        self.provider_errors.labels(
            provider=provider, error_type=error_type
        ).inc()
        error_rate = self._calculate_provider_error_rate(provider)
        self._provider_error_rates[provider].append(
            MetricPoint(time.time(), error_rate)
        )

    # ── Drift Detection and Alerting ──────────────────────────────────

    def _setup_default_alert_rules(self) -> None:
        """Setup default alert rules for common issues."""

        # Latency drift alert
        self._alert_rules.append(
            AlertRule(
                name="high_latency",
                condition=lambda: self._get_recent_average(
                    self._request_latency_history, 300
                )  # 5 min window
                > 2.0,  # 2 seconds threshold
                level=AlertLevel.WARNING,
                message="Average request latency exceeded 2 seconds",
                cooldown_seconds=300,
            )
        )

        # Cache hit rate drop alert
        self._alert_rules.append(
            AlertRule(
                name="cache_hit_rate_drop",
                condition=lambda: self._get_recent_average(
                    self._cache_hit_rate_history, 300
                )
                < 0.3,  # Below 30% hit rate
                level=AlertLevel.WARNING,
                message="Cache hit rate dropped below 30%",
                cooldown_seconds=300,
            )
        )

        # Embedding latency alert
        self._alert_rules.append(
            AlertRule(
                name="high_embedding_latency",
                condition=lambda: self._get_recent_average(
                    self._embedding_latency_history, 300
                )
                > 1.0,  # 1 second threshold
                level=AlertLevel.WARNING,
                message="Average embedding latency exceeded 1 second",
                cooldown_seconds=300,
            )
        )

        # Provider error rate alert
        self._alert_rules.append(
            AlertRule(
                name="high_provider_errors",
                condition=lambda: any(
                    self._get_recent_average(errors, 300) > 0.1
                    for errors in self._provider_error_rates.values()
                ),  # >10% error rate
                level=AlertLevel.CRITICAL,
                message="Provider error rate exceeded 10%",
                cooldown_seconds=300,
            )
        )

        # Cache effectiveness alert
        self._alert_rules.append(
            AlertRule(
                name="low_cache_effectiveness",
                condition=lambda: self._calculate_cache_effectiveness() < 0.2,
                level=AlertLevel.WARNING,
                message="Cache effectiveness (hit rate * avg similarity) below 0.2",
                cooldown_seconds=300,
            )
        )

    def _calculate_provider_error_rate(self, provider: str) -> float:
        """Calculate error rate for a specific provider."""
        # In a real implementation, we'd track requests vs errors
        # For now, return a placeholder
        return 0.0

    def _get_recent_average(
        self, history: deque[MetricPoint], window_seconds: int
    ) -> float:
        """Get average value from history within time window."""
        if not history:
            return 0.0

        cutoff_time = time.time() - window_seconds
        recent_points = [
            p.value for p in history if p.timestamp >= cutoff_time
        ]

        if not recent_points:
            return 0.0

        return sum(recent_points) / len(recent_points)

    def _calculate_cache_effectiveness(self) -> float:
        """Calculate cache effectiveness as hit rate * average similarity."""
        if self._total_requests == 0 or not self._similarity_scores:
            return 0.0

        hit_rate = self._cache_hits / self._total_requests
        avg_similarity = sum(self._similarity_scores) / len(
            self._similarity_scores
        )
        return hit_rate * avg_similarity

    def _update_gauges(self) -> None:
        """Update Prometheus gauge metrics."""
        # Cache hit rate
        hit_rate = (
            (self._cache_hits / self._total_requests * 100)
            if self._total_requests > 0
            else 0.0
        )
        self.cache_hit_rate_gauge.set(hit_rate)

        # Cache effectiveness
        effectiveness = self._calculate_cache_effectiveness()
        self.cache_effectiveness_gauge.set(effectiveness)

        # Active alerts count
        self.active_alerts_gauge.set(len(self._active_alerts))

    def _check_alert_conditions(self) -> None:
        """Check all alert rules and trigger/resolve alerts as needed."""
        current_time = time.time()
        newly_active: set[str] = set()

        for rule in self._alert_rules:
            try:
                should_trigger = rule.condition()
                is_active = rule.name in self._active_alerts
                in_cooldown = (
                    current_time - rule.last_triggered < rule.cooldown_seconds
                )

                if should_trigger and not is_active and not in_cooldown:
                    # Trigger alert
                    self._trigger_alert(rule, current_time)
                    newly_active.add(rule.name)
                elif not should_trigger and is_active:
                    # Resolve alert
                    self._resolve_alert(rule)

            except Exception as e:
                logger.warning(
                    "alert_check_failed",
                    extra={"rule": rule.name, "error": str(e)},
                )

        # Update gauges after checking alerts
        self._update_gauges()

    def _trigger_alert(self, rule: AlertRule, timestamp: float) -> None:
        """Trigger an alert."""
        rule.last_triggered = timestamp
        self._active_alerts[rule.name] = rule

        logger.warning(
            "alert_triggered",
            extra={
                "alert_name": rule.name,
                "level": rule.level.value,
                "message": rule.message,
            },
        )

        # Notify callbacks
        for callback in self._alert_callbacks:
            try:
                callback(rule, True)  # True = triggered
            except Exception as e:
                logger.warning(
                    "alert_callback_failed",
                    extra={"error": str(e)},
                )

    def _resolve_alert(self, rule: AlertRule) -> None:
        """Resolve an alert."""
        if rule.name in self._active_alerts:
            del self._active_alerts[rule.name]

            logger.info(
                "alert_resolved",
                extra={"alert_name": rule.name},
            )

            # Notify callbacks
            for callback in self._alert_callbacks:
                try:
                    callback(rule, False)  # False = resolved
                except Exception as e:
                    logger.warning(
                        "alert_callback_failed",
                        extra={"error": str(e)},
                    )

    def _drift_detection_loop(self) -> None:
        """Background thread for drift detection and alert checking."""
        while True:
            try:
                time.sleep(30)  # Check every 30 seconds
                self._check_alert_conditions()
            except Exception as e:
                logger.error(
                    "drift_detection_error",
                    extra={"error": str(e)},
                )

    def add_alert_callback(
        self, callback: Callable[[AlertRule, bool], None]
    ) -> None:
        """Add a callback to be notified when alerts trigger/resolve."""
        self._alert_callbacks.append(callback)

    # ── Readouts ────────────────────────────────────────────────────

    @property
    def total_requests(self) -> int:
        return self._total_requests

    @property
    def cache_hits(self) -> int:
        return self._cache_hits

    @property
    def cache_misses(self) -> int:
        return self._cache_misses

    @property
    def hit_rate(self) -> float:
        if self._total_requests == 0:
            return 0.0
        return (self._cache_hits / self._total_requests) * 100

    @property
    def tokens_saved(self) -> int:
        return self._tokens_saved

    @property
    def avg_similarity(self) -> float:
        if not self._similarity_scores:
            return 0.0
        return sum(self._similarity_scores) / len(self._similarity_scores)

    def estimated_saved_usd(self) -> float:
        cost_per_token = (
            settings.cost_per_1k_tokens.get(
                settings.openai_default_model, 0.03
            )
            / 1000
        )
        return self._tokens_saved * cost_per_token

    def get_recent_latency_trend(self) -> List[float]:
        """Get recent latency trend for anomaly detection."""
        if not self._request_latency_history:
            return []
        cutoff_time = time.time() - 300  # Last 5 minutes
        recent = [
            p.value
            for p in self._request_latency_history
            if p.timestamp >= cutoff_time
        ]
        return recent

    def get_cache_hit_rate_trend(self) -> List[float]:
        """Get recent cache hit rate trend."""
        # Calculate rolling hit rate
        if not self._request_latency_history:
            return []

        # For simplicity, return recent hit rate samples
        # In a real implementation, we'd track hit/miss over time windows
        current_rate = self.hit_rate / 100.0
        return [current_rate] * min(10, len(self._request_latency_history))

    def get_performance_summary(self) -> dict:
        """Get a comprehensive performance summary."""
        return {
            "requests": {
                "total": self._total_requests,
                "cache_hits": self._cache_hits,
                "cache_misses": self._cache_misses,
                "hit_rate_percent": round(self.hit_rate, 2),
            },
            "performance": {
                "avg_similarity": round(self.avg_similarity, 3),
                "cache_effectiveness": round(
                    self._calculate_cache_effectiveness(), 3
                ),
                "tokens_saved": self._tokens_saved,
                "estimated_saved_usd": round(
                    self.estimated_saved_usd(), 4
                ),
            },
            "latency": {
                "recent_avg_request_latency": round(
                    self._get_recent_average(
                        self._request_latency_history, 300
                    ),
                    3,
                ),
                "recent_avg_embedding_latency": round(
                    self._get_recent_average(
                        self._embedding_latency_history, 300
                    ),
                    3,
                ),
            },
            "alerts": {
                "active_count": len(self._active_alerts),
                "active_alerts": [
                    {
                        "name": name,
                        "level": rule.level.value,
                        "message": rule.message,
                    }
                    for name, rule in self._active_alerts.items()
                ],
            },
        }


# Global enhanced metrics instance
metrics = EnhancedMetricsCollector()