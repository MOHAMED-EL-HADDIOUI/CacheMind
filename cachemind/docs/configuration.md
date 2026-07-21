# Configuration

CacheMind is configured via environment variables.

## Cache Settings

| Variable | Default | Description |
|---|---|---|
| `CACHE_BACKEND` | `redis` | Backend: `redis` or `qdrant` |
| `CACHE_SIMILARITY_THRESHOLD` | `0.87` | Min similarity for cache hit (0-1) |
| `CACHE_TTL_SECONDS` | `86400` | Cache entry lifetime (24h) |
| `CACHE_LOCK_TTL_SECONDS` | `30` | Distributed lock timeout |

## Redis Settings

| Variable | Default | Description |
|---|---|---|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `REDIS_KEY_PREFIX` | `cachemind:` | Key namespace prefix |

## Qdrant Settings

| Variable | Default | Description |
|---|---|---|
| `QDRANT_URL` | `http://localhost:6333` | Qdrant connection URL |
| `QDRANT_COLLECTION` | `cachemind` | Collection name |

## LLM Provider Settings

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `mock` | Provider: `openai`, `anthropic`, `mock` |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI API base URL |
| `OPENAI_DEFAULT_MODEL` | `gpt-4` | Default model |

## Routing Settings

| Variable | Default | Description |
|---|---|---|
| `ROUTING_STRATEGY` | `cheapest` | Strategy: `cheapest`, `highest_quality`, `fallback` |
| `PROVIDER_FALLBACK_ORDER` | `openai,anthropic,deepseek,ollama` | Fallback order |

## Authentication Settings

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | `change-me` | JWT signing key |
| `JWT_ALGORITHM` | `HS256` | JWT algorithm |
| `JWT_EXPIRE_MINUTES` | `1440` | Token lifetime (24h) |
| `API_KEY_PREFIX` | `cm_` | API key prefix |

## Metrics Settings

| Variable | Default | Description |
|---|---|---|
| `ENABLE_METRICS` | `true` | Enable Prometheus metrics |
| `ENABLE_TRACING` | `false` | Enable OpenTelemetry tracing |

## Similarity Threshold Guide

| Threshold | Hit Rate | False Positive | Use Case |
|---|---|---|---|
| 0.50 | High (~48%) | Higher | Maximum savings |
| 0.60 | Medium (~45%) | Medium | Balanced |
| 0.70 | Lower (~35%) | Low | Conservative |
| 0.87 | Low (~12%) | Very Low | Production default |
| 0.95 | Very Low (~5%) | Minimal | Exact-like matching |

## Example .env

```env
CACHE_BACKEND=redis
CACHE_SIMILARITY_THRESHOLD=0.87
REDIS_URL=redis://localhost:6379/0
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
ROUTING_STRATEGY=cheapest
SECRET_KEY=your-production-secret-here
```
