# API Reference

## Base URL
```
http://localhost:8000
```

## Authentication
```
Authorization: Bearer <jwt_token_or_api_key>
```

## Endpoints

### Chat Completions
```
POST /v1/chat/completions
```
OpenAI-compatible. Supports `stream: true`.

### Cache Stats
```
GET /v1/cache/stats?namespace=<ns>
```

### Clear Cache
```
POST /v1/cache/clear?namespace=<ns>
```

### Invalidate by Model
```
POST /v1/cache/invalidate/model?model=gpt-4
```

### Benchmark
```
POST /v1/benchmark
```

### Metrics
```
GET /v1/metrics
```

### Auth: Login
```
POST /auth/login
Body: {"username": "...", "password": "..."}
```

### Auth: Create API Key
```
POST /auth/api-keys
Body: {"name": "...", "scopes": ["chat:completions"]}
```

### Tenants
```
POST /v1/tenants?name=tenant_A
GET  /v1/tenants
```

### Analytics
```
GET /v1/analytics/summary?model=gpt-4
GET /v1/analytics/logs?limit=100
```

### Quality
```
GET  /v1/quality/report
POST /v1/quality/evaluate?prompt=...&similarity=0.9&was_hit=true&correct=true
```

### Dashboard
```
GET /dashboard
GET /dashboard/stats
```

### Health
```
GET /health
```
