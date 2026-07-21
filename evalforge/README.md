# EvalForge v1.0

Enterprise LLM Evaluation Platform — Benchmarking, Regression Testing, Quality Assurance.

## Quick Start

```bash
pip install -e ".[dev]"
```

```python
from evalforge import Evaluator

results = Evaluator().evaluate(
    model="gpt-4",
    dataset="qa.json",
    metrics=["accuracy", "f1", "rouge"]
)
print(f"Accuracy: {results.accuracy:.1%}")
```

## CLI

```bash
evalforge evaluate --model gpt-4 --dataset qa.json --metrics accuracy,f1
evalforge benchmark --dataset qa.json --providers openai,anthropic
evalforge compare baseline_id current_id
evalforge report experiment_id --format markdown
evalforge leaderboard
```

## API

```bash
uvicorn src.main:app --reload
```

```
POST /evaluate       - Run evaluation
POST /benchmark      - Run benchmark
POST /compare        - Compare experiments
GET  /experiments    - List experiments
GET  /leaderboard    - Show leaderboard
GET  /metrics        - Prometheus metrics
GET  /health         - Health check
```

## Features

- **10 Evaluation Types**: QA, RAG, Agent, Classification, Summarization, Code Gen, Chat, Tool Calling, Safety, Reasoning
- **16+ Metrics**: Accuracy, F1, BLEU, ROUGE, Faithfulness, Hallucination Rate, Latency, Cost, etc.
- **8 Provider Support**: OpenAI, Anthropic, Gemini, Mistral, DeepSeek, Ollama, vLLM, OpenRouter
- **Experiment Tracking**: Track prompts, models, configs, and results
- **Regression Detection**: Automatically detect quality regressions
- **Benchmark Leaderboards**: Compare providers side-by-side
- **HTML Dashboards**: Visual reports with charts
- **CI/CD Integration**: GitHub Actions workflow
- **Docker + Kubernetes**: Production deployment ready

## Docker

```bash
docker-compose up -d
```

## Testing

```bash
pytest tests/ -v --cov=src
```
