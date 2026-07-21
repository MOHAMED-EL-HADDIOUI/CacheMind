# API Reference

## Base URL
```
http://localhost:8000
```

## Authentication
```
Authorization: Bearer <jwt_token_or_api_key>
```

## Chat Completions
```
POST /v1/chat/completions
```
OpenAI-compatible. Supports `stream: true`.

## Cache Management
```
GET  /v1/cache/stats?namespace=<ns>
POST /v1/cache/clear?namespace=<ns>
DELETE /v1/cache/<entry_id>
POST /v1/cache/invalidate/model?model=gpt-4
```

## Analytics
```
GET /v1/analytics/summary?model=gpt-4
GET /v1/analytics/logs?limit=100
```

## Quality
```
GET  /v1/quality/report
POST /v1/quality/evaluate?prompt=...&similarity=0.9&was_hit=true&correct=true
```

## Tenants
```
POST /v1/tenants?name=tenant_A
GET  /v1/tenants
```

## Benchmark
```
POST /v1/benchmark
```

## Auth
```
POST /auth/login
POST /auth/api-keys
GET  /auth/api-keys
DELETE /auth/api-keys/<key_id>
```

## Monitoring
```
GET /v1/metrics
GET /dashboard
GET /dashboard/stats
GET /health
```

## Interactive Docs
```
GET /docs    (Swagger)
GET /redoc   (ReDoc)
```
