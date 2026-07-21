import pytest
from evalforge.src.reports.generator import ReportGenerator
from evalforge.src.models.schemas import EvalReport, BenchmarkResult, RegressionResult


class TestReportGenerator:
    def test_init(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        assert gen._dir.exists()

    def test_eval_report_json(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        report = EvalReport(model="gpt-4", dataset="test", accuracy=0.85)
        path = gen.generate(report, format="json")
        assert path
        assert (tmp_path / "reports").exists()

    def test_eval_report_markdown(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        report = EvalReport(model="gpt-4", dataset="test", accuracy=0.85)
        path = gen.generate(report, format="markdown")
        assert path
        assert path.endswith(".md")

    def test_benchmark_report_json(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        bm = BenchmarkResult(benchmark_name="test", providers=["openai"], leaderboard=[])
        path = gen.generate(bm, format="json")
        assert path

    def test_benchmark_report_markdown(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        bm = BenchmarkResult(
            benchmark_name="test",
            providers=["openai", "anthropic"],
            leaderboard=[
                {"rank": 1, "model": "gpt-4", "accuracy": 0.95, "avg_latency_ms": 200, "total_cost_usd": 0.01},
                {"rank": 2, "model": "claude-3", "accuracy": 0.90, "avg_latency_ms": 300, "total_cost_usd": 0.005},
            ],
            comparison={
                "best_accuracy": {"model": "gpt-4", "accuracy": 0.95},
                "fastest": {"model": "gpt-4", "latency_ms": 200},
                "cheapest": {"model": "claude-3", "cost_usd": 0.005},
            },
        )
        path = gen.generate(bm, format="markdown")
        assert path

    def test_regression_report_json(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        reg = RegressionResult(
            baseline_id="a",
            current_id="b",
            regressions=["accuracy dropped"],
            improvements=["latency improved"],
            summary="mixed",
        )
        path = gen.generate(reg, format="json")
        assert path

    def test_regression_report_markdown(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        reg = RegressionResult(
            baseline_id="a",
            current_id="b",
            regressions=["accuracy dropped"],
            improvements=["latency improved"],
            summary="FAIL: 1 regression",
        )
        path = gen.generate(reg, format="markdown")
        assert path

    def test_custom_filename(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        report = EvalReport(model="gpt-4", accuracy=0.9)
        path = gen.generate(report, format="json", filename="custom_name")
        assert "custom_name" in path

    def test_eval_markdown_content(self, tmp_path):
        gen = ReportGenerator(output_dir=str(tmp_path / "reports"))
        report = EvalReport(
            model="gpt-4",
            dataset="test",
            task_type="qa",
            total_items=10,
            passed=8,
            failed=2,
            accuracy=0.8,
            avg_latency_ms=150.5,
            metric_scores={"accuracy": 0.8, "f1": 0.75},
        )
        path = gen.generate(report, format="markdown")
        with open(path) as f:
            content = f.read()
        assert "gpt-4" in content
        assert "80.0%" in content
        assert "accuracy" in content
