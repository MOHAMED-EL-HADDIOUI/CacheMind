# EvalForge Architecture

## System Overview

EvalForge is a modular evaluation platform with clean separation of concerns:

```
src/
├── api/           # FastAPI REST endpoints
├── core/          # Evaluator engine, auth, metrics
├── evaluators/    # Task-specific evaluators (QA, RAG, Agent, etc.)
├── datasets/      # Dataset loading and management
├── metrics/       # Metric implementations (quality, LLM judge, operational)
├── benchmarks/    # Benchmark runner and leaderboard
├── experiments/   # Experiment tracking and regression detection
├── providers/     # LLM provider abstractions (OpenAI, Anthropic, Mock)
├── reports/       # Report generation (JSON, Markdown)
├── visualization/ # HTML dashboard generation
├── cli/           # CLI commands
└── utils/         # Shared utilities
```

## Data Flow

1. **Dataset** → loaded via `DatasetManager`
2. **Evaluator** → calls provider, gets response, scores with metrics
3. **Report** → aggregated results with metric scores
4. **Experiment** → stored via `ExperimentTracker`
5. **Regression** → compared via `RegressionDetector`
6. **Dashboard** → rendered via `DashboardGenerator`

## Key Design Decisions

- **Pluggable providers**: Abstract `BaseProvider` with concrete implementations
- **Metric registry**: Central `METRIC_REGISTRY` dict for extensibility
- **Evaluator pattern**: One evaluator per task type, combinable via `Evaluator`
- **Experiment tracking**: File-based storage (JSON), PostgreSQL for production
- **Worst-verdict-wins**: For multi-metric evaluation, overall pass = all metrics pass
