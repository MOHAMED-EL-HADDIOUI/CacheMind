from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def cmd_evaluate(args: argparse.Namespace) -> None:
    from evalforge.src.core.evaluator import Evaluator
    from evalforge.src.models.schemas import ExperimentConfig

    config = ExperimentConfig(
        model=args.model,
        dataset_name=args.dataset,
        metrics=args.metrics.split(",") if args.metrics else ["accuracy"],
    )
    evaluator = Evaluator()
    report = evaluator.evaluate(model=args.model, dataset=args.dataset, metrics=config.metrics, config=config)

    print(f"\n{'='*60}")
    print(f"EvalForge Evaluation Report")
    print(f"{'='*60}")
    print(f"Model:       {report.model}")
    print(f"Dataset:     {report.dataset}")
    print(f"Task Type:   {report.task_type}")
    print(f"Total Items: {report.total_items}")
    print(f"Passed:      {report.passed} ({report.accuracy:.1%})")
    print(f"Failed:      {report.failed}")
    print(f"Latency:     {report.avg_latency_ms:.1f}ms avg")
    print(f"Tokens:      {report.total_tokens}")
    print(f"Cost:        ${report.total_cost_usd:.4f}")
    print(f"\nMetric Scores:")
    for metric, score in report.metric_scores.items():
        print(f"  {metric}: {score:.4f}")
    print(f"{'='*60}\n")


def cmd_benchmark(args: argparse.Namespace) -> None:
    from evalforge.src.benchmarks.runner import Benchmark

    bench = Benchmark()
    result = bench.run(
        dataset=args.dataset,
        providers=args.providers.split(",") if args.providers else ["mock"],
        metrics=args.metrics.split(",") if args.metrics else ["accuracy"],
    )

    print(f"\n{'='*60}")
    print(f"EvalForge Benchmark Results")
    print(f"{'='*60}")
    print(f"Benchmark: {result.benchmark_name}")
    print(f"Providers: {', '.join(result.providers)}")
    print(f"\nLeaderboard:")
    print(f"{'Rank':<6}{'Model':<25}{'Accuracy':<12}{'Latency':<12}{'Cost':<12}")
    print(f"{'-'*60}")
    for entry in result.leaderboard:
        print(
            f"{entry.get('rank', '-')}{'':<5}{entry['model']:<25}"
            f"{entry['accuracy']:<12.3f}{entry['avg_latency_ms']:<12.1f}"
            f"${entry['total_cost_usd']:<11.4f}"
        )
    print(f"{'='*60}\n")


def cmd_compare(args: argparse.Namespace) -> None:
    from evalforge.src.experiments.tracker import ExperimentTracker
    from evalforge.src.experiments.regression import RegressionDetector

    tracker = ExperimentTracker()
    detector = RegressionDetector()

    baseline = tracker.get_experiment(args.baseline)
    current = tracker.get_experiment(args.current)

    if not baseline or not current:
        print("Error: Experiment(s) not found")
        sys.exit(1)
    if not baseline.report or not current.report:
        print("Error: Experiment(s) missing reports")
        sys.exit(1)

    result = detector.detect(baseline.report, current.report)

    print(f"\n{'='*60}")
    print(f"EvalForge Regression Report")
    print(f"{'='*60}")
    print(f"Baseline: {args.baseline}")
    print(f"Current:  {args.current}")
    print(f"Summary:  {result.summary}")
    print(f"\nRegressions:")
    for r in result.regressions:
        print(f"  REGRESSION: {r}")
    print(f"\nImprovements:")
    for i in result.improvements:
        print(f"  IMPROVED:   {i}")
    print(f"{'='*60}\n")


def cmd_report(args: argparse.Namespace) -> None:
    from evalforge.src.experiments.tracker import ExperimentTracker
    from evalforge.src.reports.generator import ReportGenerator

    tracker = ExperimentTracker()
    gen = ReportGenerator()

    exp = tracker.get_experiment(args.experiment)
    if not exp or not exp.report:
        print("Error: Experiment not found or missing report")
        sys.exit(1)

    path = gen.generate(exp.report, format=args.format)
    print(f"Report saved to: {path}")


def cmd_leaderboard(args: argparse.Namespace) -> None:
    from evalforge.src.benchmarks.runner import Benchmark

    bench = Benchmark()
    results = []
    for name in bench.list_benchmarks():
        result = bench.get_result(name)
        if result:
            results.extend(result.leaderboard)

    if not results:
        print("No benchmark results available. Run 'evalforge benchmark' first.")
        return

    results.sort(key=lambda x: x.get("accuracy", 0), reverse=True)

    print(f"\n{'='*60}")
    print(f"EvalForge Leaderboard")
    print(f"{'='*60}")
    print(f"{'Rank':<6}{'Model':<25}{'Accuracy':<12}{'Latency':<12}{'Cost':<12}")
    print(f"{'-'*60}")
    for i, entry in enumerate(results[:20]):
        print(
            f"{i+1:<6}{entry['model']:<25}"
            f"{entry['accuracy']:<12.3f}{entry['avg_latency_ms']:<12.1f}"
            f"${entry['total_cost_usd']:<11.4f}"
        )
    print(f"{'='*60}\n")


def main() -> None:
    parser = argparse.ArgumentParser(prog="evalforge", description="EvalForge — Enterprise LLM Evaluation Platform")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    eval_p = subparsers.add_parser("evaluate", help="Run an evaluation")
    eval_p.add_argument("--model", default="mock", help="Model to evaluate")
    eval_p.add_argument("--dataset", required=True, help="Dataset file (JSON)")
    eval_p.add_argument("--metrics", default="accuracy", help="Comma-separated metrics")
    eval_p.set_defaults(func=cmd_evaluate)

    bench_p = subparsers.add_parser("benchmark", help="Run a benchmark")
    bench_p.add_argument("--dataset", required=True, help="Dataset file (JSON)")
    bench_p.add_argument("--providers", default="mock", help="Comma-separated providers")
    bench_p.add_argument("--metrics", default="accuracy", help="Comma-separated metrics")
    bench_p.set_defaults(func=cmd_benchmark)

    compare_p = subparsers.add_parser("compare", help="Compare two experiments")
    compare_p.add_argument("baseline", help="Baseline experiment ID")
    compare_p.add_argument("current", help="Current experiment ID")
    compare_p.set_defaults(func=cmd_compare)

    report_p = subparsers.add_parser("report", help="Generate a report")
    report_p.add_argument("experiment", help="Experiment ID")
    report_p.add_argument("--format", default="json", choices=["json", "markdown"], help="Report format")
    report_p.set_defaults(func=cmd_report)

    leaderboard_p = subparsers.add_parser("leaderboard", help="Show leaderboard")
    leaderboard_p.set_defaults(func=cmd_leaderboard)

    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
