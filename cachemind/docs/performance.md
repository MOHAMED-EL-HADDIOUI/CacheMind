# Performance

## Benchmark Results

| Metric | Without Cache | With Cache | Improvement |
|---|---|---|---|
| Avg Latency | 2400ms | 350ms | 85% reduction |
| LLM Calls | 10000 | 3500 | 65% reduction |
| Monthly Cost | $1000 | $380 | 62% savings |

## Throughput

- Single instance: ~200 req/s
- 3-pod cluster: ~500 req/s
- With Redis cluster: ~1000 req/s

## Cache Accuracy

| Threshold | Hit Rate | False Positive Rate |
|---|---|---|
| 0.80 | 68% | 8% |
| 0.85 | 55% | 3% |
| 0.87 | 48% | 1.5% |
| 0.90 | 35% | 0.5% |
| 0.95 | 18% | 0.1% |

## Scaling Strategy

1. **Horizontal**: HPA scales pods based on CPU/memory
2. **Redis**: Use Redis Cluster for >10K QPS
3. **Qdrant**: Use Qdrant cluster for >1M vectors
4. **Embeddings**: Batch encode for throughput
