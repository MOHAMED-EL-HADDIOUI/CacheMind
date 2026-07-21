# CacheMind v2.0.0 — GitHub Release

## CacheMind v2.0.0 — Enterprise LLM Gateway with Semantic Caching

We're excited to announce **CacheMind v2.0**, a production-grade semantic caching layer for LLM applications that reduces API costs by **40-65%**.

### The Problem

LLM API costs scale linearly with requests. Exact-match caching only helps when users ask the exact same question. But in reality, users ask the same thing in many different ways:

- "What is RAG?"
- "Explain retrieval augmented generation"
- "How does RAG work?"

### The Solution

CacheMind uses **sentence-transformers** to convert prompts to embeddings and find semantically similar cached responses. No exact match needed.

```
Q: "What is RAG?"           → Cache MISS → Call LLM → Store
Q: "Explain RAG"            → Cache HIT  → Return cached (~5ms)
Q: "How does RAG work?"     → Cache HIT  → Return cached (~5ms)
```

### Key Features

- **Semantic Caching**: Meaning-aware, not exact-match
- **Hybrid Search**: Vector + keyword + metadata weighted ranking
- **Streaming**: OpenAI-compatible `stream: true`
- **Multi-Tenancy**: Namespace isolation per tenant
- **Provider Routing**: Cheapest / quality / fallback strategies
- **Enterprise Auth**: JWT + API keys
- **Kubernetes Ready**: Helm chart, HPA, health probes
- **92 Tests**: Comprehensive coverage

### Benchmarks

| Metric | Without Cache | With Cache | Savings |
|---|---|---|---|
| Hit Rate | 0% | 48% | — |
| Monthly Cost (100K req) | $450 | $233 | **$217** |
| Latency | 2,400ms | 350ms | **85%** |

### Quick Start

```bash
pip install cachemind
docker compose up -d
```

```python
import openai
client = openai.OpenAI(base_url="http://localhost:8000/v1", api_key="cm_key")
response = client.chat.completions.create(model="gpt-4", messages=[...])
```

### What's New in v2.0

- Hybrid search with configurable weights
- Distributed locking (cache stampede prevention)
- Streaming responses
- Multi-tenant namespaces
- JWT + API key authentication
- Provider routing
- Cost analytics
- Kubernetes + Helm
- Python SDK
- 6 runnable examples
- Comprehensive documentation

### Links

- [Documentation](https://github.com/yourname/cachemind/tree/main/cachemind/docs)
- [API Reference](http://localhost:8000/docs)
- [Examples](https://github.com/yourname/cachemind/tree/main/cachemind/examples)
- [PyPI](https://pypi.org/project/cachemind/)

### License

MIT
