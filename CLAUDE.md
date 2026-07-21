# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Monorepo with three independent Python services in the LLM infrastructure space:

| Project | Description | Port |
|---|---|---|
| `cachemind/` | Semantic caching LLM gateway — reduces API costs by 40-65% via embedding-based cache lookups | 8000 |
| `guardrailx/` | AI security gateway — prompt injection, jailbreak, and PII detection | 8001 |
| `evalforge/` | LLM evaluation platform — benchmarking, regression testing, quality metrics | 8002 |

Each project is an independent FastAPI application with its own `pyproject.toml`, tests, docs, and Docker/K8s deployment configs. They integrate via HTTP (see `cachemind/examples/ecosystem_demo.py`).

## Commands

### Running services

```bash
# Docker (all-in-one) — per project's docker-compose.yml
cd cachemind && docker compose up -d

# Local dev — each project independently
cd cachemind && uvicorn app.main:app --reload --port 8000
cd guardrailx && uvicorn src.main:app --reload --port 8001
cd evalforge && uvicorn src.main:app --reload --port 8002
```

### Testing

```bash
# All projects use pytest with asyncio_mode=auto
cd <project> && python -m pytest tests/ -v --tb=short

# Run a single test file
python -m pytest tests/test_cache.py -v

# Run a single test
python -m pytest tests/test_cache.py::test_function_name -v
```

### Linting & formatting

```bash
cd <project> && ruff check . && ruff format --check .
```

### Installing

```bash
cd <project> && pip install -e ".[dev]"
```

## Architecture: CacheMind

### Request flow

```
Client → Auth (JWT/API key) → Namespace resolution → Semantic cache lookup
  ├─ Hit → Return cached response (~5ms)
  └─ Miss → Distributed lock → LLM call → Cache result → Return
```

### Key components

- **`app/cache/semantic.py`** — `SemanticCache`: high-level cache orchestrator with hybrid search, distributed locking, and namespace isolation. Uses `BaseCache` backend (Redis or Qdrant).
- **`app/cache/base.py`** — `BaseCache`: abstract interface with `store`, `hybrid_search`, `acquire_lock`, `delete_by_model`, etc.
- **`app/cache/redis_cache.py`** / **`app/cache/qdrant_cache.py`** — concrete backends.
- **`app/embeddings/encoder.py`** — `EmbeddingEncoder`: wraps `sentence-transformers/all-MiniLM-L6-v2` with cosine similarity.
- **`app/llm/base.py`** — `BaseLLMProvider`: abstract interface for LLM calls. Concrete: `MockProvider`, `OpenAIProvider`.
- **`app/router/__init__.py`** — `ProviderRouter`: routing strategies (`cheapest`, `highest_quality`, `fallback`) with health tracking and error-rate-based circuit breaking.
- **`app/middleware/llm_proxy.py`** — `LLMProxy`: intercepts chat requests, applies caching, handles SSE streaming, logs analytics.
- **`app/models/schemas.py`** — Pydantic models for all request/response types.
- **`app/analytics/`** — Request logging and cost tracking (PostgreSQL-backed).
- **`app/quality/`** — Threshold tuning from false-positive/negative analysis.
- **`app/tenancy/`** — Namespace-isolated multi-tenancy.
- **`app/metrics/prometheus.py`** — Prometheus metric counters (`/v1/metrics`).

### Routing strategies

| Strategy | Behavior |
|---|---|
| `cheapest` | DeepSeek → Ollama → Mock → OpenAI → Anthropic |
| `highest_quality` | OpenAI → Anthropic → Gemini → DeepSeek |
| `fallback` | Configured `provider_fallback_order` |

### Hybrid search formula

```
final_score = (vector_similarity × 0.7) + (keyword_score × 0.2) + (metadata_match × 0.1)
```

## Architecture: GuardRailX

### Request flow

```
Client → Auth → Security Orchestrator → Policy Engine
  ├─ BLOCK → Return security refusal
  └─ PASS/MASK → Forward to LLM → Return response
```

### Key components

- **`src/detectors/orchestrator.py`** — `SecurityOrchestrator`: runs all detectors and combines verdicts (worst wins).
- **`src/detectors/injection.py`** — 20+ regex patterns for direct/indirect injection detection.
- **`src/detectors/jailbreak.py`** — Multi-category scoring for DAN, role-play, encoding attacks.
- **`src/detectors/pii.py`** — PII detection (email, phone, SSN, API keys, credit cards) with regex + confidence scoring and masking.
- **`src/policies/engine.py`** — YAML-configurable policy engine mapping detection results to actions.
- **`src/core/gateway.py`** — `GuardRailGateway`: scan-and-forward security proxy.

## Architecture: EvalForge

### Key components

- **`src/core/evaluator.py`** — `Evaluator`: runs models against datasets, computes metrics, returns `EvalReport`.
- **`src/evaluators/`** — Task-specific evaluators (QA, RAG, Agent, Classification, Summarization, etc.).
- **`src/metrics/`** — Metric implementations: accuracy, F1, BLEU, ROUGE, LLM-as-judge, operational metrics.
- **`src/benchmarks/`** — Benchmark runner for comparing providers side-by-side.
- **`src/experiments/`** — Experiment tracking and regression detection.
- **`src/providers/`** — 8 provider implementations (OpenAI, Anthropic, Gemini, Mistral, DeepSeek, Ollama, vLLM, OpenRouter).
- **`src/datasets/`** — Dataset loading and management.

## Patterns across projects

- All three use **Python 3.12+**, **FastAPI**, **Pydantic v2**, and **`uvicorn`**.
- All share the same testing stack: **pytest** with `asyncio_mode = auto` and **ruff** for linting (line-length 100).
- Authentication in each: JWT + API key via `PyJWT` and `HTTPBearer`.
- Observability: **Prometheus** metrics endpoint at `/v1/metrics`; **OpenTelemetry** tracing in CacheMind.
- CI in each project: lint → typecheck → test → security scan → Docker build (see `cachemind/.github/workflows/ci.yml`).
- Deployment: Docker Compose + Kubernetes manifests + Helm charts available per project.
