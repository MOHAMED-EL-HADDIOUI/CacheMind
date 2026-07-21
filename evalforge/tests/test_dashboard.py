import pytest
from evalforge.src.visualization.dashboard import DashboardGenerator
from evalforge.src.models.schemas import EvalReport, BenchmarkResult


class TestDashboardGenerator:
    def test_init(self, tmp_path):
        dg = DashboardGenerator(output_dir=str(tmp_path / "dash"))
        assert dg._dir.exists()

    def test_generate_dashboard(self, tmp_path):
        dg = DashboardGenerator(output_dir=str(tmp_path / "dash"))
        reports = [
            EvalReport(model="gpt-4", dataset="test1", accuracy=0.85, avg_latency_ms=200, total_cost_usd=0.01, total_items=10, passed=8),
            EvalReport(model="claude-3", dataset="test2", accuracy=0.90, avg_latency_ms=300, total_cost_usd=0.005, total_items=10, passed=9),
        ]
        path = dg.generate_dashboard(reports, filename="test_dashboard.html")
        assert path
        assert "test_dashboard.html" in path

    def test_dashboard_content(self, tmp_path):
        dg = DashboardGenerator(output_dir=str(tmp_path / "dash"))
        reports = [EvalReport(model="gpt-4", accuracy=0.85, avg_latency_ms=200, total_cost_usd=0.01, total_items=10, passed=8)]
        path = dg.generate_dashboard(reports)
        with open(path) as f:
            content = f.read()
        assert "EvalForge Dashboard" in content
        assert "gpt-4" in content

    def test_dashboard_with_benchmarks(self, tmp_path):
        dg = DashboardGenerator(output_dir=str(tmp_path / "dash"))
        reports = [EvalReport(model="gpt-4", accuracy=0.85, avg_latency_ms=200, total_cost_usd=0.01, total_items=10, passed=8)]
        benchmarks = [
            BenchmarkResult(
                benchmark_name="test",
                leaderboard=[
                    {"rank": 1, "model": "gpt-4", "accuracy": 0.95, "avg_latency_ms": 200, "total_cost_usd": 0.01},
                ],
            )
        ]
        path = dg.generate_dashboard(reports, benchmarks=benchmarks)
        with open(path) as f:
            content = f.read()
        assert "Leaderboard" in content

    def test_empty_reports(self, tmp_path):
        dg = DashboardGenerator(output_dir=str(tmp_path / "dash"))
        path = dg.generate_dashboard([])
        assert path
        with open(path) as f:
            content = f.read()
        assert "0" in content  # 0 evaluations

    def test_custom_filename(self, tmp_path):
        dg = DashboardGenerator(output_dir=str(tmp_path / "dash"))
        path = dg.generate_dashboard([], filename="custom.html")
        assert "custom.html" in path
