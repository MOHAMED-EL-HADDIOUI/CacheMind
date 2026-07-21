from __future__ import annotations

import uuid
from datetime import datetime, timezone

from src.models.schemas import Experiment, ExperimentConfig, EvalReport


class ExperimentStore:
    """In-memory experiment store."""

    def __init__(self) -> None:
        self._experiments: dict[str, Experiment] = {}

    def create(self, config: ExperimentConfig, name: str = "") -> Experiment:
        exp_id = str(uuid.uuid4())[:8]
        exp = Experiment(
            id=exp_id,
            name=name or f"exp-{exp_id}",
            config=config,
        )
        self._experiments[exp_id] = exp
        return exp

    def get(self, exp_id: str) -> Experiment | None:
        return self._experiments.get(exp_id)

    def update_report(self, exp_id: str, report: EvalReport) -> None:
        exp = self._experiments.get(exp_id)
        if exp:
            exp.report = report

    def list_experiments(self, limit: int = 50) -> list[Experiment]:
        return list(self._experiments.values())[-limit:]

    def compare(self, baseline_id: str, current_id: str) -> dict:
        baseline = self._experiments.get(baseline_id)
        current = self._experiments.get(current_id)
        if not baseline or not current:
            return {"error": "experiment not found"}
        if not baseline.report or not current.report:
            return {"error": "reports not available"}

        changes = {}
        for metric in baseline.report.metric_scores:
            b_val = baseline.report.metric_scores[metric]
            c_val = current.report.metric_scores.get(metric, 0)
            delta = c_val - b_val
            changes[metric] = {
                "baseline": b_val,
                "current": c_val,
                "delta": round(delta, 4),
                "direction": "improved" if delta > 0 else "regressed" if delta < 0 else "unchanged",
            }

        regressions = [m for m, v in changes.items() if v["direction"] == "regressed"]
        improvements = [m for m, v in changes.items() if v["direction"] == "improved"]

        return {
            "baseline_id": baseline_id,
            "current_id": current_id,
            "metrics_changed": changes,
            "regressions": regressions,
            "improvements": improvements,
            "summary": f"{len(improvements)} improved, {len(regressions)} regressed",
        }

    def get_leaderboard(self) -> list[dict]:
        entries = []
        for exp in self._experiments.values():
            if exp.report:
                entries.append({
                    "experiment_id": exp.id,
                    "model": exp.config.model,
                    "accuracy": exp.report.accuracy,
                    "avg_latency_ms": exp.report.avg_latency_ms,
                    "metrics": exp.report.metric_scores,
                })
        entries.sort(key=lambda e: e["accuracy"], reverse=True)
        return entries


experiment_store = ExperimentStore()
