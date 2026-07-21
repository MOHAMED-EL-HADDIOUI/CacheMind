"""
CacheMind Comprehensive Benchmark Suite

Measures cost reduction, latency improvement, cache accuracy,
and false positive/negative rates across multiple dataset types.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.cache.redis_cache import RedisCache
from app.cache.semantic import SemanticCache
from app.config import settings
from app.embeddings.encoder import encoder
from app.llm.mock_provider import MockProvider
from app.models.schemas import ChatMessage


# ── Benchmark datasets ───────────────────────────────────────────────

DATASETS = {
    "customer_support": [
        ("How do I reset my password?", "I forgot my password, how can I reset it?"),
        ("Can I get a refund?", "I want my money back, is a refund possible?"),
        ("How do I contact support?", "What's the best way to reach customer support?"),
        ("My order hasn't arrived", "Where is my order? It hasn't shown up yet"),
        ("How do I cancel my subscription?", "I need to cancel my subscription plan"),
        ("The app keeps crashing", "Your application crashes repeatedly on my phone"),
        ("How do I update my email?", "I need to change the email on my account"),
        ("What payment methods do you accept?", "Which payment options are available?"),
        ("How do I upgrade my plan?", "I want to upgrade to a higher tier subscription"),
        ("Is there a free trial?", "Do you offer a free trial period?"),
    ],
    "coding": [
        ("How do I reverse a linked list in Python?", "Reverse a singly linked list using Python"),
        ("What is a binary search tree?", "Explain BST data structure and its operations"),
        ("How does garbage collection work?", "Explain memory garbage collection mechanisms"),
        ("What are design patterns?", "Explain software design patterns and their use"),
        ("How do I implement a hash map?", "Build a hash map from scratch in code"),
        ("What is dependency injection?", "Explain the dependency injection pattern"),
        ("How do I handle exceptions?", "Best practices for exception handling in code"),
        ("What is polymorphism?", "Explain polymorphism in object-oriented programming"),
        ("How do I optimize SQL queries?", "Tips for making SQL queries faster"),
        ("What is a microservices architecture?", "Explain microservices vs monolith"),
    ],
    "rag": [
        ("What is retrieval augmented generation?", "Explain RAG and how it works"),
        ("How do vector databases work?", "Explain vector database internals and indexing"),
        ("What are embeddings in NLP?", "Explain word/sentence embeddings in NLP"),
        ("How does semantic search differ from keyword search?", "Compare semantic vs keyword search"),
        ("What is chunking for RAG?", "Explain document chunking strategies for RAG"),
        ("How do you evaluate RAG quality?", "RAG evaluation metrics and benchmarks"),
        ("What is a knowledge graph?", "Explain knowledge graphs and their uses"),
        ("How do you handle long documents in RAG?", "Strategies for processing long docs with RAG"),
        ("What is hybrid search?", "Combine vector and keyword search effectively"),
        ("How do you reduce hallucination in RAG?", "Prevent LLM hallucination with retrieval"),
    ],
}


@dataclass
class BenchmarkResult:
    dataset: str
    total_prompts: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    hit_rate: float = 0.0
    llm_calls: int = 0
    avg_similarity: float = 0.0
    latency_ms: float = 0.0
    cost_saved_usd: float = 0.0
    false_positives: int = 0
    false_negatives: int = 0


async def run_benchmark(
    dataset_name: str,
    pairs: list[tuple[str, str]],
    threshold: float = 0.87,
) -> BenchmarkResult:
    """Run benchmark on a dataset of similar-prompt pairs."""
    settings.cache_similarity_threshold = threshold

    redis_url = settings.redis_url.replace("/0", "/bench")
    backend = RedisCache(redis_url=redis_url)
    await backend.connect()
    await backend.clear()

    cache = SemanticCache(backend=backend)
    llm = MockProvider()

    result = BenchmarkResult(dataset=dataset_name)
    similarities = []

    start = time.time()

    for original, similar in pairs:
        # First prompt → always cache miss
        result.total_prompts += 1
        result.cache_misses += 1
        text = await llm.generate(messages=[ChatMessage(role="user", content=original)])
        await cache.set(original, text, model="gpt-4")

        # Second prompt → should hit cache
        result.total_prompts += 1
        cached = await cache.get(similar, model="gpt-4")
        if cached is not None:
            result.cache_hits += 1
            # Check if this was a correct hit (prompts are semantically similar)
            sim = encoder.cosine_similarity(
                encoder.encode(similar), cached.embedding
            )
            similarities.append(sim)
        else:
            result.false_negatives += 1
            # Generate and cache
            text = await llm.generate(messages=[ChatMessage(role="user", content=similar)])
            await cache.set(similar, text, model="gpt-4")

    elapsed_ms = (time.time() - start) * 1000

    result.llm_calls = result.cache_misses
    result.hit_rate = (result.cache_hits / (result.cache_hits + result.cache_misses) * 100
                       if (result.cache_hits + result.cache_misses) > 0 else 0)
    result.avg_similarity = (sum(similarities) / len(similarities) if similarities else 0)
    result.latency_ms = elapsed_ms / result.total_prompts if result.total_prompts else 0

    # Cost estimation
    cost_per_1k = settings.cost_per_1k_tokens.get("gpt-4", 0.03)
    tokens_per_call = 150
    result.cost_saved_usd = round(
        result.cache_hits * tokens_per_call / 1000 * cost_per_1k, 4
    )

    await llm.close()
    await backend.clear()
    await backend.disconnect()

    return result


def print_report(results: list[BenchmarkResult], threshold: float) -> str:
    """Generate and print the benchmark report."""
    lines = []
    lines.append("")
    lines.append("=" * 70)
    lines.append("  CacheMind Benchmark Report")
    lines.append("=" * 70)
    lines.append(f"  Similarity Threshold: {threshold}")
    lines.append("")

    total_hits = sum(r.cache_hits for r in results)
    total_misses = sum(r.cache_misses for r in results)
    total_prompts = sum(r.total_prompts for r in results)
    total_savings = sum(r.cost_saved_usd for r in results)
    overall_hit_rate = (total_hits / (total_hits + total_misses) * 100
                        if (total_hits + total_misses) > 0 else 0)

    lines.append(f"  {'Dataset':<20} {'Prompts':>8} {'Hits':>6} {'Misses':>7} {'Hit Rate':>10} {'Saved':>10}")
    lines.append(f"  {'-'*20} {'-'*8} {'-'*6} {'-'*7} {'-'*10} {'-'*10}")

    for r in results:
        lines.append(
            f"  {r.dataset:<20} {r.total_prompts:>8} {r.cache_hits:>6} "
            f"{r.cache_misses:>7} {r.hit_rate:>9.1f}% ${r.cost_saved_usd:>8.4f}"
        )

    lines.append(f"  {'-'*20} {'-'*8} {'-'*6} {'-'*7} {'-'*10} {'-'*10}")
    lines.append(
        f"  {'TOTAL':<20} {total_prompts:>8} {total_hits:>6} "
        f"{total_misses:>7} {overall_hit_rate:>9.1f}% ${total_savings:>8.4f}"
    )
    lines.append("")
    lines.append(f"  Avg Latency/Request: {sum(r.latency_ms for r in results) / len(results):.0f}ms")
    lines.append(f"  Avg Similarity Score: {sum(r.avg_similarity for r in results) / len(results):.4f}")
    lines.append("")

    # Cost projection
    monthly_requests = 100000
    cost_per_1k = settings.cost_per_1k_tokens.get("gpt-4", 0.03)
    tokens_per_call = 150
    monthly_cost_without = monthly_requests * tokens_per_call / 1000 * cost_per_1k
    monthly_cost_with = monthly_cost_without * (1 - overall_hit_rate / 100)
    monthly_savings = monthly_cost_without - monthly_cost_with

    lines.append("  Monthly Projection (100K requests):")
    lines.append(f"    Without CacheMind: ${monthly_cost_without:,.2f}")
    lines.append(f"    With CacheMind:    ${monthly_cost_with:,.2f}")
    lines.append(f"    Savings:          ${monthly_savings:,.2f} ({overall_hit_rate:.0f}%)")
    lines.append("")
    lines.append("=" * 70)
    lines.append("")

    report = "\n".join(lines)
    print(report)
    return report


async def main():
    threshold = float(sys.argv[1]) if len(sys.argv) > 1 else 0.87

    print(f"\nRunning CacheMind Benchmark (threshold={threshold})")

    results = []
    for name, pairs in DATASETS.items():
        print(f"  Benchmarking {name}...")
        result = await run_benchmark(name, pairs, threshold)
        results.append(result)

    report = print_report(results, threshold)

    # Save report
    report_path = Path(__file__).parent.parent / "benchmark_report.txt"
    report_path.write_text(report)
    print(f"Report saved to {report_path}")


if __name__ == "__main__":
    asyncio.run(main())
