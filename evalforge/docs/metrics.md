# Metrics Reference

## Quality Metrics

| Metric | Description | Range |
|--------|-------------|-------|
| accuracy | Exact match after normalization | 0-1 |
| exact_match | Strict exact string match | 0-1 |
| precision | Token overlap / predicted tokens | 0-1 |
| recall | Token overlap / expected tokens | 0-1 |
| f1 | Harmonic mean of precision and recall | 0-1 |
| contains | Expected substring found in actual | 0-1 |
| rouge_l | Longest common subsequence based | 0-1 |
| bleu | N-gram precision with brevity penalty | 0-1 |
| semantic_similarity | Jaccard similarity of token sets | 0-1 |
| hallucination_rate | Unsupported tokens / total tokens | 0-1 |

## LLM Judge Metrics

| Metric | Description |
|--------|-------------|
| faithfulness | How faithful the answer is to the context |
| answer_relevance | How relevant the answer is to the question |
| groundedness | How grounded the answer is in the context |
| context_precision | How precisely the context addresses the question |
| context_recall | How well the context covers the expected answer |
| citation_correctness | Whether citations support the claims |

## Operational Metrics

| Metric | Description |
|--------|-------------|
| latency_ms | Response time in milliseconds |
| tokens_used | Estimated token count |
| cost_usd | Estimated cost in USD |
| throughput | Items processed per second |
