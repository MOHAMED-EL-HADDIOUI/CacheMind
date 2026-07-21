# Evaluation Guide

## Running Benchmarks

### Quick Benchmark
```bash
curl -X POST http://localhost:8000/v1/benchmark
```

### Full Benchmark Suite
```bash
python scripts/benchmark_full.py 0.87
```

### Custom Threshold
```bash
python scripts/benchmark_full.py 0.60
```

## Interpreting Results

### Hit Rate
- **>50%**: Excellent — most requests served from cache
- **30-50%**: Good — significant cost savings
- **<30%**: Consider lowering threshold

### Cost Savings
Based on GPT-4 pricing ($0.03/1K tokens):
- Each cache hit saves ~$0.0045 (150 tokens)
- 100K requests/month at 48% hit rate = $217/month saved

### Latency
- Cache hit: ~5ms (Redis lookup)
- Cache miss: ~2400ms (LLM call)
- Weighted average at 48% hit rate: ~1200ms

## Custom Datasets

Create a JSON file:
```json
{
  "name": "my_dataset",
  "task_type": "qa",
  "items": [
    {"input": "What is X?", "expected_output": "X is..."},
    {"input": "How does Y work?", "expected_output": "Y works by..."}
  ]
}
```

Run benchmark:
```bash
python scripts/benchmark_full.py 0.87 --dataset my_dataset.json
```
