# Reddit Post — r/LocalLLaMA, r/MachineLearning

---

### CacheMind v2.0 — Semantic caching for LLM applications (48% cost reduction)

I've been working on a semantic caching layer for LLM applications and just released v2.0.

**The problem:** LLM API costs scale linearly with requests. Exact-match caching only helps when users ask the exact same question.

**The solution:** CacheMind uses sentence-transformers to find semantically similar cached responses. So "What is RAG?" and "Explain retrieval augmented generation" both hit the same cache.

**Key features:**
- OpenAI-compatible proxy (drop-in replacement)
- Hybrid search (vector + keyword + metadata)
- Streaming support
- Multi-tenancy
- JWT + API key auth
- Kubernetes + Helm
- 92 passing tests

**Benchmarks:**
- 48% cache hit rate on real datasets
- $217/month savings at 100K requests
- 85% latency reduction

**Stack:** Python 3.12, FastAPI, sentence-transformers, Redis, Qdrant

**Links:**
- GitHub: [link]
- PyPI: `pip install cachemind`
- Docs: [link]

**Quick start:**
```bash
pip install cachemind
docker compose up -d
```

Would love feedback from the community!

---
