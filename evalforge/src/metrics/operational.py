from __future__ import annotations

import time
from typing import Any


def measure_latency(func: Any, *args: Any, **kwargs: Any) -> tuple[Any, float]:
    start = time.perf_counter()
    result = func(*args, **kwargs)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return result, elapsed_ms


def estimate_tokens(text: str) -> int:
    return len(text.split()) * 4 // 3


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    model: str = "gpt-4",
) -> float:
    pricing = {
        "gpt-4": (0.03, 0.06),
        "gpt-4-turbo": (0.01, 0.03),
        "gpt-4o": (0.005, 0.015),
        "gpt-4o-mini": (0.00015, 0.0006),
        "claude-3-opus": (0.015, 0.075),
        "claude-3-sonnet": (0.003, 0.015),
        "claude-3-haiku": (0.00025, 0.00125),
        "gemini-1.5-pro": (0.007, 0.021),
        "gemini-1.5-flash": (0.00075, 0.003),
    }
    inp, out = pricing.get(model, (0.01, 0.03))
    return (input_tokens / 1000) * inp + (output_tokens / 1000) * out


def throughput_items_per_sec(total_items: int, total_time_ms: float) -> float:
    if total_time_ms <= 0:
        return 0.0
    return (total_items / total_time_ms) * 1000
