from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evalforge.src.models.schemas import EvalReport, BenchmarkResult, RegressionResult


class ReportGenerator:
    """Generate evaluation reports in multiple formats."""

    def __init__(self, output_dir: str = "reports"):
        self._dir = Path(output_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        report: EvalReport | BenchmarkResult | RegressionResult,
        format: str = "json",
        filename: str | None = None,
    ) -> str:
        if isinstance(report, EvalReport):
            return self._eval_report(report, format, filename)
        if isinstance(report, BenchmarkResult):
            return self._benchmark_report(report, format, filename)
        if isinstance(report, RegressionResult):
            return self._regression_report(report, format, filename)
        return ""

    def _eval_report(self, report: EvalReport, format: str, filename: str | None) -> str:
        fn = filename or f"eval_{report.experiment_id or 'default'}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        if format == "json":
            path = self._dir / f"{fn}.json"
            with open(path, "w") as f:
                json.dump(report.model_dump(), f, indent=2, default=str)
            return str(path)
        if format == "markdown":
            return self._eval_to_markdown(report, fn)
        return ""

    def _eval_to_markdown(self, report: EvalReport, fn: str) -> str:
        lines = [
            f"# Evaluation Report: {report.model}",
            f"- **Dataset**: {report.dataset}",
            f"- **Task Type**: {report.task_type}",
            f"- **Total Items**: {report.total_items}",
            f"- **Passed**: {report.passed} ({report.accuracy:.1%})",
            f"- **Failed**: {report.failed}",
            f"- **Avg Latency**: {report.avg_latency_ms:.1f}ms",
            f"- **Total Tokens**: {report.total_tokens}",
            f"- **Total Cost**: ${report.total_cost_usd:.4f}",
            "",
            "## Metric Scores",
        ]
        for metric, score in report.metric_scores.items():
            lines.append(f"- **{metric}**: {score:.4f}")
        lines.append("")
        lines.append("## Detailed Results")
        for r in report.results[:10]:
            status = "PASS" if r.passed else "FAIL"
            lines.append(f"- [{status}] {r.item_id}: {r.metrics}")
        if len(report.results) > 10:
            lines.append(f"- ... and {len(report.results) - 10} more")
        path = self._dir / f"{fn}.md"
        with open(path, "w") as f:
            f.write("\n".join(lines))
        return str(path)

    def _benchmark_report(self, result: BenchmarkResult, format: str, filename: str | None) -> str:
        fn = filename or f"benchmark_{result.benchmark_name}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        if format == "json":
            path = self._dir / f"{fn}.json"
            with open(path, "w") as f:
                json.dump(result.model_dump(), f, indent=2, default=str)
            return str(path)
        if format == "markdown":
            lines = [
                f"# Benchmark: {result.benchmark_name}",
                f"- **Providers**: {', '.join(result.providers)}",
                "",
                "## Leaderboard",
                "| Rank | Model | Accuracy | Latency (ms) | Cost ($) |",
                "|------|-------|----------|--------------|----------|",
            ]
            for entry in result.leaderboard:
                lines.append(
                    f"| {entry['rank']} | {entry['model']} | {entry['accuracy']:.3f} | "
                    f"{entry['avg_latency_ms']:.1f} | ${entry['total_cost_usd']:.4f} |"
                )
            if result.comparison and "best_accuracy" in result.comparison:
                lines.extend([
                    "",
                    "## Provider Comparison",
                    f"- **Best Accuracy**: {result.comparison['best_accuracy']['model']} ({result.comparison['best_accuracy']['accuracy']:.3f})",
                    f"- **Fastest**: {result.comparison['fastest']['model']} ({result.comparison['fastest']['latency_ms']:.1f}ms)",
                    f"- **Cheapest**: {result.comparison['cheapest']['model']} (${result.comparison['cheapest']['cost_usd']:.4f})",
                ])
            path = self._dir / f"{fn}.md"
            with open(path, "w") as f:
                f.write("\n".join(lines))
            return str(path)
        return ""

    def _regression_report(self, result: RegressionResult, format: str, filename: str | None) -> str:
        fn = filename or f"regression_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        if format == "json":
            path = self._dir / f"{fn}.json"
            with open(path, "w") as f:
                json.dump(result.model_dump(), f, indent=2, default=str)
            return str(path)
        if format == "markdown":
            lines = [
                "# Regression Report",
                f"- **Baseline**: {result.baseline_id}",
                f"- **Current**: {result.current_id}",
                f"- **Summary**: {result.summary}",
                "",
                "## Regressions",
            ]
            for r in result.regressions:
                lines.append(f"- REGRESSION: {r}")
            lines.append("")
            lines.append("## Improvements")
            for i in result.improvements:
                lines.append(f"- IMPROVED: {i}")
            path = self._dir / f"{fn}.md"
            with open(path, "w") as f:
                f.write("\n".join(lines))
            return str(path)
        return ""
