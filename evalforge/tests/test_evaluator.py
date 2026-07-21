import pytest
from evalforge.src.core.evaluator import Evaluator
from evalforge.src.models.schemas import Dataset, DatasetItem, ExperimentConfig


def _make_dataset(items: list[dict] | None = None) -> Dataset:
    if items is None:
        items = [
            {"id": "1", "input": "What is 2+2?", "expected_output": "4"},
            {"id": "2", "input": "What is 3+3?", "expected_output": "6"},
            {"id": "3", "input": "What is 5+5?", "expected_output": "10"},
        ]
    ds_items = [DatasetItem(**item) for item in items]
    return Dataset(name="test", items=ds_items)


class TestEvaluatorInit:
    def test_default_init(self):
        e = Evaluator()
        assert e._provider is None
        assert e._metrics_engine is None

    def test_init_with_provider(self):
        e = Evaluator(provider="mock")
        assert e._provider == "mock"


class TestEvaluatorAccuracy:
    def test_perfect_accuracy(self):
        ds = _make_dataset([
            {"id": "1", "input": "q1", "expected_output": "a1"},
            {"id": "2", "input": "q2", "expected_output": "a2"},
        ])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["accuracy"])
        assert report.accuracy == 1.0
        assert report.passed == 2
        assert report.failed == 0

    def test_zero_accuracy(self):
        ds = _make_dataset([
            {"id": "1", "input": "q1", "expected_output": "expected1"},
        ])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["accuracy"])
        assert report.accuracy == 0.0

    def test_partial_accuracy(self):
        ds = _make_dataset([
            {"id": "1", "input": "q1", "expected_output": "a1"},
            {"id": "2", "input": "q2", "expected_output": "a2"},
        ])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["accuracy"])
        assert report.accuracy == 0.5


class TestEvaluatorMetrics:
    def test_f1_metric(self):
        ds = _make_dataset([{"id": "1", "input": "q", "expected_output": "hello world"}])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["f1"])
        assert "f1" in report.metric_scores

    def test_multiple_metrics(self):
        ds = _make_dataset([{"id": "1", "input": "q", "expected_output": "hello world"}])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["accuracy", "f1", "rouge"])
        assert "accuracy" in report.metric_scores
        assert "f1" in report.metric_scores
        assert "rouge" in report.metric_scores

    def test_latency_tracking(self):
        ds = _make_dataset([{"id": "1", "input": "q", "expected_output": "a"}])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds)
        assert report.avg_latency_ms >= 0


class TestEvaluatorDataset:
    def test_empty_dataset(self):
        ds = Dataset(name="empty", items=[])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds)
        assert report.total_items == 0
        assert report.accuracy == 0.0

    def test_large_dataset(self):
        items = [{"id": str(i), "input": f"q{i}", "expected_output": f"a{i}"} for i in range(100)]
        ds = _make_dataset(items)
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["accuracy"])
        assert report.total_items == 100


class TestEvaluatorModel:
    def test_model_name_in_report(self):
        ds = _make_dataset([{"id": "1", "input": "q", "expected_output": "a"}])
        e = Evaluator()
        report = e.evaluate(model="gpt-4o", dataset=ds)
        assert report.model == "gpt-4o"

    def test_dataset_name_in_report(self):
        ds = Dataset(name="my_dataset", items=[DatasetItem(id="1", input="q", expected_output="a")])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds)
        assert report.dataset == "my_dataset"


class TestEvaluatorPassFail:
    def test_all_pass(self):
        ds = _make_dataset([
            {"id": "1", "input": "q", "expected_output": "a"},
        ])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["accuracy"])
        assert report.passed == 1
        assert report.failed == 0

    def test_all_fail(self):
        ds = _make_dataset([
            {"id": "1", "input": "q", "expected_output": "expected"},
        ])
        e = Evaluator()
        report = e.evaluate(model="mock", dataset=ds, metrics=["exact_match"])
        assert report.passed == 0
        assert report.failed == 1
