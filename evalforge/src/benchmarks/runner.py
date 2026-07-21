from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from evalforge.src.models.schemas import (
    BenchmarkResult,
    Dataset,
    DatasetItem,
    EvalReport,
    EvalTaskType,
    ExperimentConfig,
)
from evalforge.src.core.evaluator import Evaluator


class Benchmark:
    """Run benchmarks across multiple providers and generate leaderboards."""

    def __init__(self):
        self._datasets: dict[str, Dataset] = {}
        self._results: dict[str, BenchmarkResult] = {}

    def load(self, path: str | Dataset) -> Dataset:
        if isinstance(path, Dataset):
            return path
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Benchmark dataset not found: {path}")
        with open(p) as f:
            data = json.load(f)
        items = [DatasetItem(**item) for item in data.get("items", data if isinstance(data, list) else [])]
        ds = Dataset(
            name=data.get("name", p.stem),
            task_type=EvalTaskType(data.get("task_type", "qa")),
            items=items,
        )
        self._datasets[ds.name] = ds
        return ds

    def run(
        self,
        dataset: str | Dataset,
        providers: list[str] | None = None,
        metrics: list[str] | None = None,
        models: list[str] | None = None,
    ) -> BenchmarkResult:
        if isinstance(dataset, str):
            ds = self._datasets.get(dataset) or self.load(dataset)
        else:
            ds = dataset

        providers = providers or ["mock"]
        metrics = metrics or ["accuracy", "f1"]
        models = models or [f"{p}-default" for p in providers]

        reports: list[EvalReport] = []
        for provider, model in zip(providers, models):
            evaluator = Evaluator()
            config = ExperimentConfig(model=model, dataset_name=ds.name, metrics=metrics)
            report = evaluator.evaluate(model=model, dataset=ds, metrics=metrics, config=config)
            reports.append(report)

        leaderboard = self._build_leaderboard(reports)
        comparison = self._compare_providers(reports)

        result = BenchmarkResult(
            benchmark_name=ds.name,
            providers=providers,
            reports=reports,
            leaderboard=leaderboard,
            comparison=comparison,
        )

        self._results[ds.name] = result
        return result

    def _build_leaderboard(self, reports: list[EvalReport]) -> list[dict[str, Any]]:
        entries = []
        for r in reports:
            entries.append({
                "model": r.model,
                "accuracy": r.accuracy,
                "avg_latency_ms": r.avg_latency_ms,
                "total_cost_usd": r.total_cost_usd,
                "metric_scores": r.metric_scores,
            })
        entries.sort(key=lambda x: x["accuracy"], reverse=True)
        for i, e in enumerate(entries):
            e["rank"] = i + 1
        return entries

    def _compare_providers(self, reports: list[EvalReport]) -> dict[str, Any]:
        if len(reports) < 2:
            return {"error": "Need at least 2 providers to compare"}
        best_accuracy = max(reports, key=lambda r: r.accuracy)
        fastest = min(reports, key=lambda r: r.avg_latency_ms)
        cheapest = min(reports, key=lambda r: r.total_cost_usd)
        return {
            "best_accuracy": {"model": best_accuracy.model, "accuracy": best_accuracy.accuracy},
            "fastest": {"model": fastest.model, "latency_ms": fastest.avg_latency_ms},
            "cheapest": {"model": cheapest.model, "cost_usd": cheapest.total_cost_usd},
        }

    def get_result(self, benchmark_name: str) -> BenchmarkResult | None:
        return self._results.get(benchmark_name)

    def list_benchmarks(self) -> list[str]:
        return list(self._datasets.keys())
