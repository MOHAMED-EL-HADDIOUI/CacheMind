import pytest
from evalforge.src.core.evaluator import Evaluator
from evalforge.src.models.schemas import Dataset, DatasetItem, ExperimentConfig
from evalforge.src.experiments.tracker import ExperimentTracker
from evalforge.src.experiments.regression import RegressionDetector
from evalforge.src.reports.generator import ReportGenerator
from evalforge.src.datasets.manager import DatasetManager
from evalforge.src.metrics.registry import compute_metric


class TestEndToEndEvaluation:
    """Full evaluation pipeline: create dataset → evaluate → track → compare → report."""

    def test_full_pipeline(self, tmp_path):
        # 1. Create dataset
        dm = DatasetManager(datasets_dir=str(tmp_path / "datasets"))
        ds = dm.create_dataset("qa_test", [
            {"id": "1", "input": "What is 2+2?", "expected_output": "4"},
            {"id": "2", "input": "What is 3+3?", "expected_output": "6"},
        ])
        dm.save(ds, str(tmp_path / "datasets" / "qa_test.json"))

        # 2. Evaluate
        evaluator = Evaluator()
        config = ExperimentConfig(model="mock", metrics=["accuracy", "f1"])
        report = evaluator.evaluate(model="mock", dataset=ds, metrics=["accuracy", "f1"], config=config)

        assert report.total_items == 2
        assert report.model == "mock"

        # 3. Track experiment
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "experiments"))
        exp = tracker.create_experiment("baseline", config)
        tracker.save_report(exp.id, report)

        fetched = tracker.get_experiment(exp.id)
        assert fetched.report.total_items == 2

        # 4. Generate report
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        path = gen.generate(report, format="json")
        assert path

    def test_compare_pipeline(self, tmp_path):
        # Create two experiments and compare
        tracker = ExperimentTracker(storage_dir=str(tmp_path / "experiments"))

        config1 = ExperimentConfig(model="gpt-4", metrics=["accuracy"])
        exp1 = tracker.create_experiment("baseline", config1)
        tracker.save_report(exp1.id, EvalReport(model="gpt-4", accuracy=0.8, metric_scores={"accuracy": 0.8}))

        config2 = ExperimentConfig(model="gpt-4o", metrics=["accuracy"])
        exp2 = tracker.create_experiment("current", config2)
        tracker.save_report(exp2.id, EvalReport(model="gpt-4o", accuracy=0.9, metric_scores={"accuracy": 0.9}))

        detector = RegressionDetector()
        result = detector.detect(
            tracker.get_experiment(exp1.id).report,
            tracker.get_experiment(exp2.id).report,
        )
        assert len(result.improvements) > 0

    def test_benchmark_and_report(self, tmp_path):
        from evalforge.src.benchmarks.runner import Benchmark

        bm = Benchmark()
        ds = Dataset(name="bench_test", items=[
            DatasetItem(id="1", input="q1", expected_output="a1"),
            DatasetItem(id="2", input="q2", expected_output="a2"),
        ])
        result = bm.run(dataset=ds, providers=["mock"], metrics=["accuracy"])

        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        path = gen.generate(result, format="markdown")
        assert path
        with open(path) as f:
            content = f.read()
        assert "bench_test" in content


class TestMetricRegistryIntegration:
    def test_all_quality_metrics(self):
        expected = "hello world"
        actual = "hello world"
        for name in ["accuracy", "exact_match", "precision", "recall", "f1", "contains", "rouge", "rouge_l", "bleu", "semantic_similarity", "hallucination_rate"]:
            score = compute_metric(name, expected, actual)
            assert 0.0 <= score <= 1.0, f"Metric {name} out of range: {score}"

    def test_metric_variety(self):
        score1 = compute_metric("accuracy", "hello", "hello")
        score2 = compute_metric("accuracy", "hello", "world")
        assert score1 > score2

    def test_unknown_metric(self):
        score = compute_metric("unknown_metric", "a", "b")
        assert score == 0.0
