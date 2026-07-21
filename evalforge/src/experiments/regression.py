from __future__ import annotations

from typing import Any

from evalforge.src.models.schemas import EvalReport, RegressionResult


class RegressionDetector:
    """Detect quality regressions between baseline and current reports."""

    def __init__(self, thresholds: dict[str, float] | None = None):
        self._thresholds = thresholds or {
            "accuracy": -0.05,
            "f1": -0.05,
            "precision": -0.05,
            "recall": -0.05,
            "rouge": -0.05,
            "bleu": -0.05,
            "faithfulness": -0.05,
            "hallucination_rate": 0.1,
            "latency_ms": 100.0,
        }

    def detect(self, baseline: EvalReport, current: EvalReport) -> RegressionResult:
        metrics_changed: dict[str, dict[str, float]] = {}
        regressions: list[str] = []
        improvements: list[str] = []

        all_metrics = set(baseline.metric_scores.keys()) | set(current.metric_scores.keys())
        for metric in all_metrics:
            base_val = baseline.metric_scores.get(metric, 0.0)
            curr_val = current.metric_scores.get(metric, 0.0)
            delta = curr_val - base_val

            metrics_changed[metric] = {"baseline": base_val, "current": curr_val, "delta": delta}

            threshold = self._thresholds.get(metric, -0.1)
            if metric == "hallucination_rate":
                if delta > threshold:
                    regressions.append(f"{metric}: {base_val:.3f} -> {curr_val:.3f} (+{delta:.3f})")
                elif delta < -threshold:
                    improvements.append(f"{metric}: {base_val:.3f} -> {curr_val:.3f} ({delta:.3f})")
            else:
                if delta < threshold:
                    regressions.append(f"{metric}: {base_val:.3f} -> {curr_val:.3f} ({delta:+.3f})")
                elif delta > abs(threshold):
                    improvements.append(f"{metric}: {base_val:.3f} -> {curr_val:.3f} (+{delta:.3f})")

        if baseline.avg_latency_ms > 0 and current.avg_latency_ms > 0:
            lat_delta = current.avg_latency_ms - baseline.avg_latency_ms
            if lat_delta > 100:
                regressions.append(f"latency: {baseline.avg_latency_ms:.1f}ms -> {current.avg_latency_ms:.1f}ms (+{lat_delta:.1f}ms)")
            elif lat_delta < -50:
                improvements.append(f"latency: {baseline.avg_latency_ms:.1f}ms -> {current.avg_latency_ms:.1f}ms ({lat_delta:.1f}ms)")

        summary = f"{'PASS' if not regressions else 'FAIL'}: {len(improvements)} improvements, {len(regressions)} regressions"

        return RegressionResult(
            baseline_id=baseline.experiment_id,
            current_id=current.experiment_id,
            metrics_changed=metrics_changed,
            regressions=regressions,
            improvements=improvements,
            summary=summary,
        )
