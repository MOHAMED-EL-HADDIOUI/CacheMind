# Benchmarking Guide

## Running Benchmarks

```python
from evalforge.src.benchmarks.runner import Benchmark

bench = Benchmark()
result = bench.run(
    dataset="qa.json",
    providers=["openai", "anthropic"],
    metrics=["accuracy", "f1", "latency"]
)

for entry in result.leaderboard:
    print(f"{entry['rank']}. {entry['model']}: {entry['accuracy']:.3f}")
```

## Custom Datasets

```bash
# Create JSON dataset
echo '{"name": "my_bench", "items": [{"input": "q1", "expected_output": "a1"}]}' > bench.json

# Run benchmark
evalforge benchmark --dataset bench.json --providers openai,anthropic
```

## Leaderboard

```bash
evalforge leaderboard
```

Output:
```
Rank  Model                    Accuracy    Latency     Cost
1     gpt-4o                   0.950       200.0ms     $0.0050
2     claude-3-sonnet          0.920       300.0ms     $0.0030
3     gpt-4                    0.900       400.0ms     $0.0100
```

## Provider Comparison

```python
comparison = bench.compare()
# Returns: best_accuracy, fastest, cheapest
```
