# Architecture

## System Overview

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
    └─────────────┘
```

## Request Flow

1. **Authentication** — JWT or API key validated
2. **Namespace resolution** — Tenant context extracted
3. **Cache lookup** — Hybrid search (vector + keyword + metadata)
4. **Cache hit** → Return cached response (~5ms)
5. **Cache miss** → Distributed lock → LLM call → Cache → Return
6. **Analytics** — Request logged with cost, latency, similarity

## Hybrid Search

```
final_score = (vector_similarity × 0.7) + (keyword_score × 0.2) + (metadata_match × 0.1)
```

## Provider Routing

| Strategy | Behavior |
|---|---|
| `cheapest` | Lowest-cost provider first |
| `highest_quality` | Best model first |
| `fallback` | Tries providers in order on failure |

## Multi-Tenancy

Each tenant gets an isolated namespace:
- `tenant_A` → `cachemind:ns:tenant_A:*`
- `tenant_B` → `cachemind:ns:tenant_B:*`

No cross-tenant cache leakage.
