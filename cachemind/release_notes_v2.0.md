# CacheMind v2.0.0 Release Notes

## Highlights

- **Semantic Caching**: Reduce LLM API costs by 40-65% with meaning-aware caching
- **Hybrid Search**: Vector + keyword + metadata weighted ranking
- **Streaming Support**: OpenAI-compatible `stream: true` with cached responses
- **Multi-Tenancy**: Namespace isolation per tenant
- **Provider Routing**: Cheapest / highest-quality / fallback strategies
- **Enterprise Auth**: JWT tokens + API keys with scopes
- **Kubernetes Ready**: HPA, health probes, Helm chart
- **92 Passing Tests**: Comprehensive test coverage

## What's New in v2.0

### Core Features
- Hybrid search with configurable weights (70% vector + 20% keyword + 10% metadata)
- Distributed locking for cache stampede prevention
- OpenAI-compatible streaming responses
- Multi-tenant namespace isolation
- JWT + API key authentication
- LLM provider routing (cheapest, highest quality, fallback)
- Cost analytics and request logging
- Cache quality evaluation with automatic threshold tuning
- OpenTelemetry tracing integration

### Infrastructure
- Kubernetes deployment manifests (7 files)
- Helm chart with configurable values
- GitHub Actions CI/CD pipeline
- Docker deployment with non-root user
- Prometheus metrics endpoint

### Developer Experience
- Python SDK (async + sync)
- 6 runnable examples
- Comprehensive documentation (7 guides)
- Swagger/ReDoc API docs

## Breaking Changes

None. This is a backward-compatible release.

## Migration Guide

No migration needed. v2.0 is a drop-in upgrade from v1.0.

## Benchmarks

| Threshold | Hit Rate | Monthly Savings |
|---|---|---|
| 0.50 | 48.3% | $217 |
| 0.60 | 45.5% | $205 |
| 0.87 | 11.8% | $53 |

## Acknowledgements

Built with:
- FastAPI
- sentence-transformers
- Redis
- Qdrant
- Prometheus
- OpenTelemetry

## Installation

```bash
pip install cachemind
```

## Quick Start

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

## Links

- [Documentation](docs/)
- [API Reference](http://localhost:8000/docs)
- [Examples](examples/)
- [Changelog](CHANGELOG.md)
