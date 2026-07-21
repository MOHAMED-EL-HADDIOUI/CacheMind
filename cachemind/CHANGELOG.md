# Changelog

All notable changes to CacheMind will be documented in this file.

## [2.0.0] - 2026-07-19

### Added
- Hybrid search (vector + keyword + metadata weighted scoring)
- Distributed locking with Redis (cache stampede prevention)
- OpenAI-compatible streaming responses (`stream: true`)
- Multi-tenant namespace isolation
- JWT + API key authentication
- LLM provider routing (cheapest / highest quality / fallback)
- Cost analytics and request logging
- Cache quality evaluation with automatic threshold tuning
- OpenTelemetry tracing integration
- Kubernetes deployment manifests (7 files)
- Helm chart
- GitHub Actions CI/CD pipeline
- Python SDK (async + sync)
- Grafana dashboard (JSON)
- Integration examples (LangChain, LlamaIndex, OpenAI SDK, LiteLLM)
- Comprehensive benchmark suite
- 92 passing tests
- Qdrant backend with full v2 feature parity

### Changed
- Refactored cache backend with abstract interface
- Enhanced Redis cache with hybrid search
- Updated API routes with auth and namespace support
- Improved proxy middleware with streaming and locking

## [1.0.0] - 2026-07-18

### Added
- Initial release
- Semantic caching with sentence-transformers
- Redis + Qdrant backends
- OpenAI-compatible API
- TTL management
- Cache invalidation
- Prometheus metrics
- HTML dashboard
- Docker deployment
- 23 passing tests
