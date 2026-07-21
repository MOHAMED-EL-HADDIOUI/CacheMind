from __future__ import annotations

import re
import math
from collections import Counter


def exact_match(expected: str, actual: str) -> float:
    return 1.0 if expected.strip().lower() == actual.strip().lower() else 0.0


def contains_match(expected: str, actual: str) -> float:
    return 1.0 if expected.strip().lower() in actual.strip().lower() else 0.0


def accuracy(expected: str, actual: str) -> float:
    return exact_match(expected, actual)


def precision(expected: str, actual: str) -> float:
    exp_tokens = set(expected.lower().split())
    act_tokens = set(actual.lower().split())
    if not act_tokens:
        return 0.0
    return len(exp_tokens & act_tokens) / len(act_tokens)


def recall(expected: str, actual: str) -> float:
    exp_tokens = set(expected.lower().split())
    act_tokens = set(actual.lower().split())
    if not exp_tokens:
        return 0.0
    return len(exp_tokens & act_tokens) / len(exp_tokens)


def f1_score(expected: str, actual: str) -> float:
    p = precision(expected, actual)
    r = recall(expected, actual)
    if p + r == 0:
        return 0.0
    return 2 * p * r / (p + r)


def _ngrams(text: str, n: int) -> Counter:
    tokens = text.lower().split()
    return Counter(tuple(tokens[i:i+n]) for i in range(len(tokens) - n + 1))


def bleu_score(expected: str, actual: str, max_n: int = 4) -> float:
    if not actual.strip():
        return 0.0
    actual_tokens = actual.lower().split()
    expected_tokens = expected.lower().split()
    max_n = min(max_n, len(actual_tokens), len(expected_tokens))
    if max_n == 0:
        return 0.0

    scores = []
    for n in range(1, max_n + 1):
        exp_ng = _ngrams(expected, n)
        act_ng = _ngrams(actual, n)
        if not act_ng:
            scores.append(0.0)
            continue
        clipped = sum(min(count, exp_ng.get(ng, 0)) for ng, count in act_ng.items())
        total = sum(act_ng.values())
        scores.append(clipped / total if total > 0 else 0.0)

    if not scores or any(s == 0 for s in scores):
        return 0.0

    avg_log = sum(math.log(s) for s in scores) / len(scores)
    brevity = min(1.0, math.exp(1 - len(expected_tokens) / max(len(actual_tokens), 1)))
    return brevity * math.exp(avg_log)


def _lcs_length(a: list, b: list) -> int:
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i-1] == b[j-1]:
                dp[i][j] = dp[i-1][j-1] + 1
            else:
                dp[i][j] = max(dp[i-1][j], dp[i][j-1])
    return dp[m][n]


def rouge_l(expected: str, actual: str) -> float:
    exp_tokens = expected.lower().split()
    act_tokens = actual.lower().split()
    if not exp_tokens or not act_tokens:
        return 0.0
    lcs = _lcs_length(exp_tokens, act_tokens)
    precision = lcs / len(act_tokens) if act_tokens else 0
    recall = lcs / len(exp_tokens) if exp_tokens else 0
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def semantic_similarity(expected: str, actual: str) -> float:
    """Simple token-overlap based similarity (no embedding model needed)."""
    exp_tokens = set(expected.lower().split())
    act_tokens = set(actual.lower().split())
    if not exp_tokens or not act_tokens:
        return 0.0
    intersection = exp_tokens & act_tokens
    union = exp_tokens | act_tokens
    return len(intersection) / len(union) if union else 0.0


def hallucination_rate(expected: str, actual: str, context: str = "") -> float:
    """Estimate hallucination by checking if actual contains tokens not in expected or context."""
    if not actual.strip():
        return 0.0
    act_tokens = set(actual.lower().split())
    source_tokens = set(expected.lower().split()) | set(context.lower().split())
    if not act_tokens:
        return 0.0
    novel = act_tokens - source_tokens
    return len(novel) / len(act_tokens)


METRIC_FUNCTIONS = {
    "accuracy": accuracy,
    "exact_match": exact_match,
    "precision": precision,
    "recall": recall,
    "f1": f1_score,
    "bleu": bleu_score,
    "rouge_l": rouge_l,
    "semantic_similarity": semantic_similarity,
    "hallucination_rate": hallucination_rate,
    "contains_match": contains_match,
}


def compute_metric(name: str, expected: str, actual: str, context: str = "") -> float:
    fn = METRIC_FUNCTIONS.get(name)
    if fn is None:
        return 0.0
    if name == "hallucination_rate":
        return fn(expected, actual, context)
    return fn(expected, actual)
