import pytest
from evalforge.src.core.metrics import MetricsCollector


class TestMetricsCollector:
    def test_init(self):
        mc = MetricsCollector()
        assert mc._evaluations is not None

    def test_record_evaluation(self):
        mc = MetricsCollector()
        mc.record_evaluation("gpt-4", "test", "success")
        mc.record_evaluation("gpt-4", "test", "success")
        summary = mc.get_summary()
        assert summary["evaluations"] == 2

    def test_record_request(self):
        mc = MetricsCollector()
        mc.record_request("POST", "/evaluate", "200")
        mc.record_request("GET", "/health", "200")
        summary = mc.get_summary()
        assert summary["requests"] == 2

    def test_record_latency(self):
        mc = MetricsCollector()
        mc.record_latency("evaluate", 0.5)
        mc.record_latency("evaluate", 1.2)
        metrics = mc.get_metrics()
        assert "evalforge_latency_seconds" in metrics

    def test_record_item(self):
        mc = MetricsCollector()
        mc.record_item("gpt-4", "qa")
        mc.record_item("gpt-4", "qa")
        mc.record_item("claude-3", "rag")

    def test_record_tokens(self):
        mc = MetricsCollector()
        mc.record_tokens("gpt-4", 100)
        mc.record_tokens("gpt-4", 200)

    def test_record_cost(self):
        mc = MetricsCollector()
        mc.record_cost("gpt-4", 0.01)
        mc.record_cost("gpt-4", 0.02)

    def test_get_metrics_format(self):
        mc = MetricsCollector()
        mc.record_evaluation("gpt-4", "test", "ok")
        metrics = mc.get_metrics()
        assert isinstance(metrics, str)
        assert "evalforge" in metrics

    def test_get_summary(self):
        mc = MetricsCollector()
        mc.record_evaluation("gpt-4", "test", "ok")
        mc.record_request("POST", "/eval", "200")
        summary = mc.get_summary()
        assert "evaluations" in summary
        assert "requests" in summary
