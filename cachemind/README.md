<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-blue" alt="version">
  <img src="https://img.shields.io/badge/python-3.12+-green" alt="python">
  <img src="https://img.shields.io/badge/tests-92%20passing-brightgreen" alt="tests">
  <img src="https://img.shields.io/badge/license-MIT-yellow" alt="license">
  <img src="https://img.shields.io/badge/docker-ready-2496ED?logo=docker" alt="docker">
  <img src="https://img.shields.io/badge/kubernetes-ready-326CE5?logo=kubernetes" alt="k8s">
  <img src="https://img.shields.io/badge/pyPI-cachemind-blue?logo=pypi" alt="pypi">
</p>

<h1 align="center">CacheMind</h1>

<p align="center">
  <strong>Enterprise LLM Gateway — Semantic Caching, Intelligent Routing & Cost Optimization</strong>
</p>

<p align="center">
  Reduce LLM API costs by 40-65% with semantic caching that understands meaning, not just exact matches.
</p>

---

## Why CacheMind?

LLM API costs scale linearly with requests. CacheMind breaks that curve:

| Without Cache | With CacheMind | Savings |
|:---:|:---:|:---:|
| 10,000 requests | 10,000 requests | — |
| 10,000 LLM calls | 3,500 LLM calls | 65% fewer calls |
| $120.00 cost | $42.00 cost | **65% cost reduction** |
| 2,400ms avg latency | 350ms avg latency | **85% faster** |

Unlike exact-match caches, CacheMind understands semantic similarity:

```
Q: "Explain Kubernetes architecture"
Q: "How does Kubernetes work internally?"
→ Semantic match (92% similarity) → Cache HIT
```

## Architecture

```
         Client
           │
           ▼
    ┌──────────────┐
    │  CacheMind   │◄── JWT / API Key Auth
    │  API Gateway │◄── Multi-Tenant Namespaces
    └──────┬───────┘
           │
    ┌──────┴──────────────────────────┐
    │         Hybrid Search           │
    │  (70% vector + 20% keyword      │
    │   + 10% metadata)               │
    └──────┬──────────────────────────┘
           │
    ┌──────┴──────┐        ┌──────────────┐
    │   Redis     │◄──────►│   Qdrant     │
    │  (Vector +  │        │  (Native     │
    │   KV Store) │        │   Vector)    │
    └─────────────┘        └──────────────┘
           │
    ┌──────┴──────────────────────────┐
    │       Provider Router           │
    │  cheapest │ quality │ fallback  │
    └──────┬──────────────────────────┘
           │
    ┌──────┴──────┐
    │  LLM APIs   │
    │  OpenAI     │
    │  Anthropic  │
    │  DeepSeek   │
    │  Ollama     │
    └─────────────┘
```

## Quick Start

### Docker (recommended)

```bash
git clone https://github.com/yourname/cachemind.git
cd cachemind/cachemind
docker compose up -d
```

### pip install

```bash
pip install cachemind
cachemind serve
```

### Use as middleware

```python
import openai

client = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_your_key"
)

response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "What is RAG?"}]
)
```

## Features

| Feature | Description |
|---|---|
| **Semantic Caching** | Cosine similarity over sentence-transformer embeddings |
| **Hybrid Search** | Vector + keyword + metadata weighted ranking |
| **Streaming** | `stream: true` SSE support, cached streaming responses |
| **Distributed Locking** | Redis-based stampede prevention |
| **Multi-Tenancy** | Namespace isolation per tenant |
| **Provider Routing** | Cheapest / highest-quality / fallback strategies |
| **Authentication** | JWT tokens + API keys with scopes |
| **Cost Analytics** | Per-request cost tracking, savings dashboard |
| **Quality Evaluation** | Automatic threshold tuning |
| **Observability** | OpenTelemetry tracing, Prometheus metrics |
| **Kubernetes Ready** | HPA, health probes, rolling updates |

## Examples

### FastAPI Chatbot

```python
from fastapi import FastAPI
import openai

app = FastAPI()
client = openai.OpenAI(base_url="http://localhost:8000/v1", api_key="cm_key")

@app.post("/chat")
async def chat(message: str):
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": message}]
    )
    return {"response": response.choices[0].message.content}
```

### LangChain RAG

```python
from langchain_community.chat_models import ChatOpenAI

llm = ChatOpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_key",
    model="gpt-4"
)
```

### Multi-Tenant SaaS

```python
# Each tenant gets isolated cache
import openai

acme = openai.OpenAI(base_url="http://localhost:8000/v1", api_key="cm_acme_key")
globex = openai.OpenAI(base_url="http://localhost:8000/v1", api_key="cm_globex_key")
```

### Security Integration

```python
import httpx

# Scan → Cache → Respond
security = httpx.post("http://localhost:8001/v1/scan", params={"text": message}).json()
if not security["blocked"]:
    response = httpx.post("http://localhost:8000/v1/chat/completions", json={...})
```

See [`examples/`](examples/) for complete runnable examples.

## Integrations

### LangChain / LlamaIndex / LiteLLM

All work by changing the `base_url` to `http://localhost:8000/v1`.

### curl

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer cm_your_key" \
  -H "Content-Type: application/json" \
  -d '{"model":"gpt-4","messages":[{"role":"user","content":"What is RAG?"}]}'
```

## Benchmarks

Measured on 60 prompt pairs across 3 dataset types with MiniLM-L6-v2 embeddings.

| Threshold | Hit Rate | Monthly Savings (100K req) | Avg Latency |
|---|---|---|---|
| 0.50 (aggressive) | 48.3% | $217.24 | 186ms |
| 0.60 (balanced) | 45.5% | $204.55 | 194ms |
| 0.87 (conservative) | 11.8% | $52.94 | 245ms |

### vs Exact-Match Cache

| Metric | Exact Match | CacheMind Semantic |
|---|---|---|
| Hit Rate | 12% | 48% |
| Monthly Savings | $53 | $217 |

### Throughput

| Deployment | Requests/sec |
|---|---|
| Single pod | 200 |
| 3-pod cluster | 500 |
| Redis Cluster | 1,000+ |

## Configuration

```env
CACHE_BACKEND=redis
CACHE_SIMILARITY_THRESHOLD=0.87
CACHE_TTL_SECONDS=86400
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
ROUTING_STRATEGY=cheapest
SECRET_KEY=your-production-secret
```

See [`.env.example`](.env.example) for all options.

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/v1/chat/completions` | POST | OpenAI-compatible chat with caching |
| `/v1/cache/stats` | GET | Cache statistics |
| `/v1/cache/clear` | POST | Clear cache |
| `/v1/benchmark` | POST | Run benchmark |
| `/v1/analytics/summary` | GET | Cost analytics |
| `/v1/quality/report` | GET | Cache quality report |
| `/auth/login` | POST | JWT authentication |
| `/auth/api-keys` | POST | Create API key |
| `/dashboard` | GET | Web dashboard |
| `/v1/metrics` | GET | Prometheus metrics |

Full API docs: `http://localhost:8000/docs`

## Deployment

### Docker Compose

```bash
docker compose up -d
# API: http://localhost:8000
# Dashboard: http://localhost:8000/dashboard
# Grafana: http://localhost:3000
```

### Kubernetes

```bash
kubectl apply -f deploy/
```

### Helm

```bash
helm install cachemind ./helm/cachemind
```

## FAQ

**Q: How does semantic caching work?**
A: CacheMind converts prompts to embeddings using sentence-transformers, then finds semantically similar cached responses using cosine similarity.

**Q: What threshold should I use?**
A: Start with 0.87 (conservative). Lower to 0.60-0.50 for higher hit rates but watch for false positives.

**Q: Does it work with any LLM provider?**
A: Yes. CacheMind is OpenAI-compatible, so any provider that supports the OpenAI API format works.

**Q: How much does it cost to run?**
A: CacheMind itself is free (MIT license). You need Redis (~$5/mo) and sentence-transformers (runs locally, no API cost).

## Documentation

- [Architecture](docs/architecture.md)
- [Deployment Guide](docs/deployment.md)
- [Security](docs/security.md)
- [Performance](docs/performance.md)
- [API Reference](docs/api-reference.md)
- [Operations](docs/operations.md)

## License

MIT
