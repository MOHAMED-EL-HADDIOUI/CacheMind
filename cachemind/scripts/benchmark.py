#!/usr/bin/env python3
"""CacheMind benchmark script.

Compares performance with and without semantic caching by running
a batch of semantically similar prompts through the system.

Usage:
    python scripts/benchmark.py
    python scripts/benchmark.py --threshold 0.85 --requests 500
"""
from __future__ import annotations

import argparse
import asyncio
import sys
import time
from pathlib import Path

# Add parent dir to path so we can import app modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.cache.redis_cache import RedisCache
from app.cache.semantic import SemanticCache
from app.config import settings
from app.embeddings.encoder import encoder
from app.llm.mock_provider import MockProvider
from app.models.schemas import BenchmarkResult, ChatMessage


# ── Test prompt dataset ───────────────────────────────────────────────

PROMPT_GROUPS = [
    # Group 1: RAG
    ["What is RAG?", "Explain retrieval augmented generation", "Tell me about RAG systems",
     "How does retrieval augmented generation work?", "RAG explained"],
    # Group 2: Kubernetes
    ["Explain Kubernetes", "How does Kubernetes work?", "What is K8s?",
     "Describe Kubernetes architecture", "Kubernetes internals"],
    # Group 3: Transformers
    ["What are transformers in AI?", "Explain the transformer architecture",
     "How do transformers work?", "Tell me about the transformer model"],
    # Group 4: Docker
    ["What is Docker?", "Explain containerization", "How does Docker work?",
     "Docker and containers explained"],
    # Group 5: Neural Networks
    ["What are neural networks?", "Explain deep learning",
     "How do neural networks learn?", "Tell me about neural nets"],
    # Group 6: Python
    ["What is Python?", "Explain the Python language",
     "Why use Python for ML?", "Python programming overview"],
    # Group 7: SQL
    ["What is SQL?", "Explain relational databases",
     "How does SQL work?", "SQL fundamentals"],
    # Group 8: Caching
    ["What is caching?", "How does caching work?",
     "Explain cache systems", "Types of caching strategies"],
    # Group 9: APIs
    ["What is a REST API?", "Explain RESTful services",
     "How do APIs work?", "REST vs GraphQL"],
    # Group 10: Machine Learning
    ["What is machine learning?", "Explain supervised learning",
     "How does ML work?", "Machine learning basics"],
]


def build_prompt_list(count: int) -> list[str]:
    """Build a list of *count* prompts by cycling through groups."""
    prompts = []
    idx = 0
    while len(prompts) < count:
        group = PROMPT_GROUPS[idx % len(PROMPT_GROUPS)]
        prompts.append(group[len(prompts) // len(PROMPT_GROUPS) % len(group)])
        idx += 1
    return prompts[:count]


async def run_benchmark(num_requests: int, threshold: float) -> BenchmarkResult:
    """Run the benchmark and return results."""
    settings.cache_similarity_threshold = threshold

    redis_url = settings.redis_url.replace("/0", "/3")
    backend = RedisCache(redis_url=redis_url)
    await backend.connect()
    await backend.clear()

    cache = SemanticCache(backend=backend)
    llm = MockProvider()

    prompts = build_prompt_list(num_requests)
    llm_calls = 0
    cache_hits_count = 0
    total = len(prompts)
    start = time.time()

    for prompt in prompts:
        result = await cache.get(prompt)
        if result is not None:
            cache_hits_count += 1
        else:
            llm_calls += 1
            text = await llm.generate(messages=[ChatMessage(role="user", content=prompt)])
            await cache.set(prompt, text, model=settings.openai_default_model)

    elapsed = time.time() - start
    hit_rate = (cache_hits_count / total * 100) if total else 0
    avoided = total - llm_calls

    tokens_per_call = 150
    cost_per_1k = settings.cost_per_1k_tokens.get(settings.openai_default_model, 0.03)
    total_cost_without = total * tokens_per_call / 1000 * cost_per_1k
    total_cost_with = llm_calls * tokens_per_call / 1000 * cost_per_1k
    savings = total_cost_without - total_cost_with

    await llm.close()
    await backend.clear()
    await backend.disconnect()

    result = BenchmarkResult(
        total_requests=total,
        hit_rate=round(hit_rate, 1),
        llm_calls=llm_calls,
        cache_hits=cache_hits_count,
        llm_calls_avoided=avoided,
        estimated_cost_reduction_pct=round(hit_rate, 1),
        estimated_savings_usd=round(savings, 4),
    )
    return result, elapsed


def print_report(result: BenchmarkResult, elapsed: float) -> None:
    """Pretty-print the benchmark report."""
    print("\n" + "=" * 55)
    print("  CacheMind Benchmark Report")
    print("=" * 55)
    print(f"  Requests:          {result.total_requests:,}")
    print(f"  Hit Rate:          {result.hit_rate:.1f}%")
    print(f"  Cache Hits:        {result.cache_hits:,}")
    print(f"  LLM Calls:         {result.llm_calls:,}")
    print(f"  Calls Avoided:     {result.llm_calls_avoided:,}")
    print(f"  Cost Reduction:    {result.estimated_cost_reduction_pct:.1f}%")
    print(f"  Est. Savings:      ${result.estimated_savings_usd:.2f}")
    print(f"  Time:              {elapsed:.2f}s")
    print(f"  Throughput:        {result.total_requests / elapsed:.0f} req/s")
    print("=" * 55 + "\n")


async def main():
    parser = argparse.ArgumentParser(description="CacheMind Benchmark")
    parser.add_argument("--requests", type=int, default=100, help="Number of requests")
    parser.add_argument("--threshold", type=float, default=0.87, help="Similarity threshold")
    args = parser.parse_args()

    print(f"\nRunning benchmark: {args.requests} requests, threshold={args.threshold}")
    result, elapsed = await run_benchmark(args.requests, args.threshold)
    print_report(result, elapsed)


if __name__ == "__main__":
    asyncio.run(main())
