from __future__ import annotations

from typing import Any

from evalforge.src.metrics.quality import (
    accuracy,
    bleu,
    contains,
    exact_match,
    f1_score,
    hallucination_rate,
    precision,
    recall,
    rouge_l,
    semantic_similarity,
)
from evalforge.src.metrics.llm_judge import LLMJudge
from evalforge.src.metrics.operational import estimate_cost, estimate_tokens, measure_latency, throughput_items_per_sec

METRIC_REGISTRY: dict[str, Any] = {
    "accuracy": accuracy,
    "exact_match": exact_match,
    "precision": precision,
    "recall": recall,
    "f1": f1_score,
    "contains": contains,
    "rouge": rouge_l,
    "rouge_l": rouge_l,
    "bleu": bleu,
    "semantic_similarity": semantic_similarity,
    "hallucination_rate": hallucination_rate,
}


def compute_metric(name: str, expected: str, actual: str) -> float:
    fn = METRIC_REGISTRY.get(name)
    if fn:
        return fn(expected, actual)
    return 0.0
