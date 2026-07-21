# CacheMind Demo

Run CacheMind with the full monitoring stack.

## Quick Start

```bash
cd demo
docker compose up -d
```

## Services

| Service | URL | Description |
|---|---|---|
| CacheMind API | http://localhost:8000 | Main API |
| Swagger Docs | http://localhost:8000/docs | Interactive API docs |
| Dashboard | http://localhost:8000/dashboard | Web dashboard |
| Prometheus | http://localhost:9090 | Metrics |
| Grafana | http://localhost:3000 | Dashboards (admin/admin) |

## Try It

### 1. Health Check

```bash
curl http://localhost:8000/health
```

### 2. Send a Chat Request

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "What is machine learning?"}]
  }'
```

### 3. Send a Similar Request (Cache Hit)

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "Explain machine learning"}]
  }'
```

### 4. Check Cache Stats

```bash
curl http://localhost:8000/v1/cache/stats
```

### 5. Run Benchmark

```bash
curl -X POST http://localhost:8000/v1/benchmark
```

## Using Real LLM

1. Copy `.env.example` to `.env`
2. Add your OpenAI API key
3. Change `LLM_PROVIDER=openai`
4. Restart: `docker compose up -d`

## Stop

```bash
docker compose down
```

## Clean Up

```bash
docker compose down -v
```
