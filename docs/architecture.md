# Architecture

## System Overview

```
                    ┌─────────────┐
                    │   Client    │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  CacheMind  │
                    │   API       │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
     ┌────────▼───────┐ ┌──▼───────┐ ┌─▼──────────┐
     │ Auth + Tenancy │ │ Provider │ │  Analytics  │
     │                │ │  Router  │ │             │
     └────────┬───────┘ └──┬───────┘ └─┬──────────┘
              │            │            │
              └────────────┼────────────┘
                           │
                    ┌──────▼──────┐
                    │  Semantic   │
                    │   Cache     │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
     ┌────────▼───────┐ ┌──▼───────┐ ┌─▼──────────┐
     │    Redis       │ │  Qdrant  │ │ Embeddings  │
     │  (Vector +     │ │ (Native  │ │ (MiniLM)    │
     │   KV Store)    │ │  Vector) │ │             │
     └────────────────┘ └──────────┘ └─────────────┘
```

## Request Flow

1. **Authentication** — JWT or API key validated
2. **Namespace resolution** — Tenant context extracted
3. **Cache lookup** — Hybrid search (vector + keyword + metadata)
4. **Cache hit** → Return cached response (latency: ~5ms)
5. **Cache miss** → Distributed lock acquired → LLM called → Response cached → Returned
6. **Analytics** — Request logged with cost, latency, similarity data
7. **Streaming** — SSE chunks forwarded to client if `stream: true`

## Hybrid Search Ranking

```
final_score = (vector_similarity × 0.7) + (keyword_score × 0.2) + (metadata_match × 0.1)
```

## Provider Routing

| Strategy | Behavior |
|---|---|
| `cheapest` | Routes to lowest-cost provider first |
| `highest_quality` | Routes to best model first (GPT-4 → Claude → ...) |
| `fallback` | Tries providers in configured order on failure |

## Multi-Tenancy

Each tenant gets an isolated namespace:
- `tenant_A` → `cachemind:ns:tenant_A:*`
- `tenant_B` → `cachemind:ns:tenant_B:*`

No cross-tenant cache leakage.
