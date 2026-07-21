# API Reference

## Endpoints

### Health
```
GET /health
Response: { "status": "healthy", "version": "1.0.0", "service": "evalforge" }
```

### Authentication
```
POST /auth/login
Body: { "username": "admin", "password": "admin" }
Response: { "access_token": "...", "token_type": "bearer", "expires_in": 1440 }

POST /auth/api-keys
Body: { "name": "my-key", "scopes": ["evaluate"] }
Response: { "id": "...", "name": "...", "full_key": "ef_..." }

GET /auth/api-keys
Response: [{ "id": "...", "name": "...", "revoked": false }]
```

### Evaluation
```
POST /evaluate
Body: { "model": "gpt-4", "dataset": "qa.json", "metrics": ["accuracy"] }
Response: EvalReport
```

### Benchmark
```
POST /benchmark
Body: { "dataset": "qa.json", "providers": ["openai", "anthropic"] }
Response: BenchmarkResult
```

### Experiments
```
GET /experiments
Response: [Experiment]

GET /experiments/{id}
Response: Experiment
```

### Comparison
```
POST /compare
Body: { "baseline_id": "...", "current_id": "..." }
Response: RegressionResult
```

### Leaderboard
```
GET /leaderboard
Response: [{ "rank": 1, "model": "...", "accuracy": 0.95 }]
```

### Metrics
```
GET /metrics
Response: Prometheus text format
```

## Authentication

All endpoints (except `/health`) accept:
- `Authorization: Bearer <token>` (JWT from login)
- `Authorization: Bearer ef_...` (API key)
