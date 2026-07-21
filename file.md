 LLMOps — "CacheMind"
Semantic caching layer that cuts your API bill in half
Instead of exact-match caching, every prompt gets embedded and compared against past prompt embeddings by cosine similarity. A hit above threshold returns the cached response instantly — no API call. A TTL plus an invalidation hook keeps stale answers from lingering.

Stack: Redis or Qdrant, lightweight embedding model, FastAPI middleware in front of the LLM API
Key features: similarity-based cache keys (catches paraphrases), configurable threshold, TTL + invalidation, cost/hit-rate dashboard
Why it matters: treats the LLM app as a system with a cost curve — this is the project that shows up on an invoice