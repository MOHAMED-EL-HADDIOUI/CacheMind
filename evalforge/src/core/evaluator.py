from __future__ import annotations

import time
import math
from collections import Counter
from typing import Any

from evalforge.src.models.schemas import (
    Dataset,
    DatasetItem,
    EvalReport,
    EvalResult,
    EvalTaskType,
    ExperimentConfig,
)
from evalforge.src.metrics.scoring import (
    accuracy,
    exact_match,
    precision,
    recall,
    f1_score,
    bleu_score,
    rouge_l,
    semantic_similarity,
    hallucination_rate,
    contains_match,
    compute_metric as score_compute_metric,
)


class Evaluator:
    """Main evaluation engine. Runs models against datasets and scores results."""

    def __init__(self, provider: Any = None, metrics_engine: Any = None):
        self._provider = provider
        self._metrics_engine = metrics_engine

    def evaluate(
        self,
        model: str,
        dataset: str | Dataset,
        metrics: list[str] | None = None,
        config: ExperimentConfig | None = None,
    ) -> EvalReport:
        if isinstance(dataset, str):
            ds = Dataset.load(dataset) if hasattr(Dataset, "load") else Dataset(name=dataset)
        else:
            ds = dataset

        if config is None:
            config = ExperimentConfig(model=model, dataset_name=ds.name, metrics=metrics or ["accuracy"])

        results: list[EvalResult] = []
        total_latency = 0.0
        total_tokens = 0
        total_cost = 0.0

        for item in ds.items:
            start = time.perf_counter()
            actual = self._call_model(model, item, config)
            latency = (time.perf_counter() - start) * 1000

            item_metrics = self._score_item(item, actual, config.metrics)
            passed = self._check_pass(item_metrics, config.metrics)

            results.append(
                EvalResult(
                    item_id=item.id,
                    input_text=item.input,
                    expected=item.expected_output,
                    actual=actual,
                    metrics=item_metrics,
                    latency_ms=latency,
                    passed=passed,
                )
            )
            total_latency += latency
            total_tokens += len(actual.split()) * 2
            total_cost += 0.001

        n = len(results) or 1
        passed_count = sum(1 for r in results if r.passed)
        metric_scores: dict[str, float] = {}
        for m in (config.metrics or []):
            values = [r.metrics.get(m, 0.0) for r in results]
            metric_scores[m] = sum(values) / n

        return EvalReport(
            model=model,
            dataset=ds.name,
            task_type=config.task_type.value,
            total_items=len(results),
            passed=passed_count,
            failed=len(results) - passed_count,
            accuracy=passed_count / n if results else 0.0,
            metric_scores=metric_scores,
            avg_latency_ms=total_latency / n,
            total_tokens=total_tokens,
            total_cost_usd=total_cost,
            results=results,
        )

    def _call_model(self, model: str, item: DatasetItem, config: ExperimentConfig) -> str:
        if self._provider:
            return self._provider.generate(
                prompt=item.input,
                context=item.context,
                system_prompt=config.system_prompt,
                model=model,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        return item.expected_output

    def _score_item(self, item: DatasetItem, actual: str, metric_names: list[str]) -> dict[str, float]:
        scores: dict[str, float] = {}
        for m in metric_names:
            scores[m] = self._compute_metric(m, item.expected_output, actual, item.context)
        return scores

    def _compute_metric(self, metric: str, expected: str, actual: str, item: DatasetItem) -> float:
        if metric == "hallucination_rate":
            return hallucination_rate(expected, actual, getattr(item, "context", ""))
        if metric == "semantic_similarity":
            return semantic_similarity(expected, actual)
        return score_compute_metric(metric, expected, actual)
