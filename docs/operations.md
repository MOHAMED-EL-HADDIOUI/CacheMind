# Operations

## Monitoring

### Prometheus Metrics
- `cachemind_requests_total` — Total requests
- `cachemind_cache_hits_total` — Cache hits
- `cachemind_cache_misses_total` — Cache misses
- `cachemind_tokens_saved_total` — Tokens saved via caching

### Grafana Dashboard
Access at `http://localhost:3000` (admin/admin)

## Troubleshooting

### High False Positive Rate
Increase `CACHE_SIMILARITY_THRESHOLD` (e.g., 0.87 → 0.91)

### Cache Not Hitting
- Check threshold isn't too high
- Verify embeddings are generated correctly
- Check Redis connectivity

### Memory Issues
- Reduce `CACHE_TTL_SECONDS`
- Enable `cleanup_expired` worker
- Scale Redis memory

### Slow Queries
- Reduce `top_k` in search
- Use Qdrant native vector search instead of Redis brute-force
- Enable embedding batching

## Runbooks

### Clear All Cache
```bash
curl -X POST http://localhost:8000/v1/cache/clear
```

### Rotate API Keys
```bash
# Create new key
curl -X POST /auth/api-keys -d '{"name":"rotated"}'
# Revoke old key
curl -X DELETE /auth/api-keys/<old_key_id>
```

### Scale Deployment
```bash
kubectl -n cachemind scale deployment cachemind-api --replicas=5
```
