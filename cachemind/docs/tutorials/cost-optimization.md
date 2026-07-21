# Tutorial: Cost Optimization

Maximize your savings with CacheMind.

## Understanding Costs

LLM costs are typically:
- **Input tokens**: $0.01 - $0.03 per 1K tokens
- **Output tokens**: $0.02 - $0.06 per 1K tokens

CacheMind saves by avoiding redundant LLM calls.

## Step 1: Find Your Threshold

```bash
# Test different thresholds
for threshold in 0.50 0.60 0.70 0.80 0.87; do
  echo "Testing threshold: $threshold"
  curl -X POST http://localhost:8000/v1/benchmark
done
```

## Step 2: Analyze Your Traffic

```python
import httpx

# Get analytics
stats = httpx.get("http://localhost:8000/v1/analytics/summary").json()

print(f"Total requests: {stats['total_requests']}")
print(f"Hit rate: {stats['hit_rate']}%")
print(f"Tokens saved: {stats['tokens_saved']}")
print(f"Cost saved: ${stats['total_savings_usd']}")
```

## Step 3: Optimize Settings

### For Maximum Savings
```env
CACHE_SIMILARITY_THRESHOLD=0.50
CACHE_TTL_SECONDS=86400
```

### For Production (Balanced)
```env
CACHE_SIMILARITY_THRESHOLD=0.87
CACHE_TTL_SECONDS=86400
```

### For Exact Matching
```env
CACHE_SIMILARITY_THRESHOLD=0.95
CACHE_TTL_SECONDS=3600
```

## Step 4: Monitor Over Time

```python
# Track savings
stats = httpx.get("http://localhost:8000/v1/analytics/summary").json()

monthly_requests = 100000
tokens_per_request = 150
cost_per_1k = 0.03  # GPT-4

total_cost_without = monthly_requests * tokens_per_request / 1000 * cost_per_1k
total_cost_with = total_cost_without * (1 - stats['hit_rate'] / 100)

print(f"Without CacheMind: ${total_cost_without:.2f}/month")
print(f"With CacheMind: ${total_cost_with:.2f}/month")
print(f"Savings: ${total_cost_without - total_cost_with:.2f}/month")
```

## Cost Projection Calculator

| Monthly Requests | Hit Rate | Tokens/Request | Model | Monthly Savings |
|---|---|---|---|---|
| 10,000 | 48% | 150 | GPT-4 | $21.70 |
| 50,000 | 48% | 150 | GPT-4 | $108.50 |
| 100,000 | 48% | 150 | GPT-4 | $217.00 |
| 100,000 | 48% | 150 | GPT-4o | $36.00 |
| 100,000 | 48% | 150 | GPT-4o-mini | $1.08 |

## Tips

1. **Start conservative**: Begin with 0.87, lower if needed
2. **Monitor false positives**: Check if wrong answers are being served
3. **Use namespaces**: Separate caches for different use cases
4. **Set appropriate TTLs**: Longer TTL = more hits but stale data
5. **Track ROI**: Use `/v1/analytics/summary` to measure savings

## Next Steps

- [Configuration](../configuration.md) — All settings
- [Operations](../operations.md) — Monitoring and troubleshooting
