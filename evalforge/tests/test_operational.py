import pytest
from evalforge.src.metrics.operational import (
    measure_latency,
    estimate_tokens,
    estimate_cost,
    throughput_items_per_sec,
)


class TestMeasureLatency:
    def test_basic(self):
        result, latency = measure_latency(lambda: "hello")
        assert result == "hello"
        assert latency >= 0

    def test_with_args(self):
        result, latency = measure_latency(lambda x, y: x + y, 1, 2)
        assert result == 3

    def test_with_kwargs(self):
        result, latency = measure_latency(lambda x=0: x * 2, x=5)
        assert result == 10


class TestEstimateTokens:
    def test_basic(self):
        tokens = estimate_tokens("hello world")
        assert tokens > 0

    def test_empty(self):
        tokens = estimate_tokens("")
        assert tokens == 0

    def test_long_text(self):
        tokens = estimate_tokens(" ".join(["word"] * 100))
        assert tokens > 100


class TestEstimateCost:
    def test_gpt4(self):
        cost = estimate_cost(1000, 500, "gpt-4")
        assert cost > 0

    def test_gpt4o(self):
        cost = estimate_cost(1000, 500, "gpt-4o")
        assert cost > 0

    def test_claude3(self):
        cost = estimate_cost(1000, 500, "claude-3-opus")
        assert cost > 0

    def test_unknown_model(self):
        cost = estimate_cost(1000, 500, "unknown-model")
        assert cost > 0

    def test_zero_tokens(self):
        cost = estimate_cost(0, 0, "gpt-4")
        assert cost == 0.0


class TestThroughput:
    def test_basic(self):
        t = throughput_items_per_sec(100, 1000)
        assert t == 100.0

    def test_zero_time(self):
        t = throughput_items_per_sec(100, 0)
        assert t == 0.0

    def test_zero_items(self):
        t = throughput_items_per_sec(0, 1000)
        assert t == 0.0

    def test_large_batch(self):
        t = throughput_items_per_sec(10000, 5000)
        assert t == 2000.0
