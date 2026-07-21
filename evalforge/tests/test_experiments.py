import pytest
from evalforge.src.experiments.tracker import ExperimentTracker
from evalforge.src.experiments.regression import RegressionDetector
from evalforge.src.models.schemas import EvalReport, ExperimentConfig


class TestExperimentTracker:
    def test_init(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        assert tracker._dir.exists()

    def test_create_experiment(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        config = ExperimentConfig(model="gpt-4", metrics=["accuracy"])
        exp = tracker.create_experiment("test-exp", config)
        assert exp.id
        assert exp.name == "test-exp"

    def test_get_experiment(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        exp = tracker.create_experiment("test", ExperimentConfig())
        fetched = tracker.get_experiment(exp.id)
        assert fetched is not None
        assert fetched.id == exp.id

    def test_get_nonexistent(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        assert tracker.get_experiment("nonexistent") is None

    def test_list_experiments(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        tracker.create_experiment("e1", ExperimentConfig())
        tracker.create_experiment("e2", ExperimentConfig())
        assert len(tracker.list_experiments()) == 2

    def test_save_report(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        exp = tracker.create_experiment("test", ExperimentConfig())
        report = EvalReport(model="gpt-4", accuracy=0.85)
        tracker.save_report(exp.id, report)
        fetched = tracker.get_experiment(exp.id)
        assert fetched.report.accuracy == 0.85

    def test_compare_experiments(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        e1 = tracker.create_experiment("baseline", ExperimentConfig())
        e2 = tracker.create_experiment("current", ExperimentConfig())
        tracker.save_report(e1.id, EvalReport(model="gpt-4", accuracy=0.8, metric_scores={"f1": 0.75}))
        tracker.save_report(e2.id, EvalReport(model="gpt-4o", accuracy=0.9, metric_scores={"f1": 0.88}))
        result = tracker.compare(e1.id, e2.id)
        assert "delta" in result
        assert result["delta"]["accuracy"] == pytest.approx(0.1)

    def test_compare_missing_experiment(self, tmp_path):
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "exp"))
        result = tracker.compare("a", "b")
        assert "error" in result


class TestRegressionDetector:
    def test_no_regression(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", accuracy=0.9, metric_scores={"accuracy": 0.9})
        current = EvalReport(model="b", accuracy=0.9, metric_scores={"accuracy": 0.9})
        result = detector.detect(baseline, current)
        assert len(result.regressions) == 0

    def test_accuracy_regression(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", accuracy=0.9, metric_scores={"accuracy": 0.9})
        current = EvalReport(model="b", accuracy=0.7, metric_scores={"accuracy": 0.7})
        result = detector.detect(baseline, current)
        assert len(result.regressions) > 0
        assert "accuracy" in result.regressions[0]

    def test_accuracy_improvement(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", accuracy=0.7, metric_scores={"accuracy": 0.7})
        current = EvalReport(model="b", accuracy=0.95, metric_scores={"accuracy": 0.95})
        result = detector.detect(baseline, current)
        assert len(result.improvements) > 0

    def test_latency_regression(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", avg_latency_ms=100.0)
        current = EvalReport(model="b", avg_latency_ms=500.0)
        result = detector.detect(baseline, current)
        assert len(result.regressions) > 0

    def test_latency_improvement(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", avg_latency_ms=500.0)
        current = EvalReport(model="b", avg_latency_ms=100.0)
        result = detector.detect(baseline, current)
        assert len(result.improvements) > 0

    def test_hallucination_regression(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", metric_scores={"hallucination_rate": 0.05})
        current = EvalReport(model="b", metric_scores={"hallucination_rate": 0.2})
        result = detector.detect(baseline, current)
        assert len(result.regressions) > 0

    def test_summary_pass(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", accuracy=0.9, metric_scores={"accuracy": 0.9})
        current = EvalReport(model="b", accuracy=0.9, metric_scores={"accuracy": 0.9})
        result = detector.detect(baseline, current)
        assert "PASS" in result.summary

    def test_summary_fail(self):
        detector = RegressionDetector()
        baseline = EvalReport(model="a", accuracy=0.9, metric_scores={"accuracy": 0.9})
        current = EvalReport(model="b", accuracy=0.6, metric_scores={"accuracy": 0.6})
        result = detector.detect(baseline, current)
        assert "FAIL" in result.summary

    def test_custom_thresholds(self):
        detector = RegressionDetector(thresholds={"accuracy": -0.2})
        baseline = EvalReport(model="a", accuracy=0.9, metric_scores={"accuracy": 0.9})
        current = EvalReport(model="b", accuracy=0.75, metric_scores={"accuracy": 0.75})
        result = detector.detect(baseline, current)
        assert len(result.regressions) == 0
