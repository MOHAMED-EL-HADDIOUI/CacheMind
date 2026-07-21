from __future__ import annotations

import math
from collections import Counter


def accuracy(expected: str, actual: str) -> float:
    return 1.0 if expected.strip().lower() == actual.strip().lower() else 0.0


def exact_match(expected: str, actual: str) -> float:
    return 1.0 if expected.strip() == actual.strip() else 0.0


def precision(expected: str, actual: str) -> float:
    exp = set(expected.lower().split())
    act = set(actual.lower().split())
    return len(exp & act) / len(act) if act else 0.0


def recall(expected: str, actual: str) -> float:
    exp = set(expected.lower().split())
    act = set(actual.lower().split())
    return len(exp & act) / len(exp) if exp else 0.0


def f1_score(expected: str, actual: str) -> float:
    p = precision(expected, actual)
    r = recall(expected, actual)
    return 2 * p * r / (p + r) if (p + r) > 0 else 0.0


def contains(expected: str, actual: str) -> float:
    return 1.0 if expected.strip().lower() in actual.strip().lower() else 0.0


def rouge_l(expected: str, actual: str) -> float:
    e_tokens = expected.lower().split()
    a_tokens = actual.lower().split()
    if not e_tokens or not a_tokens:
        return 0.0
    lcs_len = _lcs_length(e_tokens, a_tokens)
    p = lcs_len / len(a_tokens)
    r = lcs_len / len(e_tokens)
    return 2 * p * r / (p + r) if (p + r) > 0 else 0.0


def _lcs_length(a: list[str], b: list[str]) -> int:
    m, n = len(a), len(b)
    if m == 0 or n == 0:
        return 0
    prev = [0] * (n + 1)
    for i in range(1, m + 1):
        curr = [0] * (n + 1)
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = max(curr[j - 1], prev[j])
        prev = curr
    return prev[n]


def bleu(expected: str, actual: str, max_n: int = 4) -> float:
    e_tokens = expected.lower().split()
    a_tokens = actual.lower().split()
    if not a_tokens or not e_tokens:
        return 0.0
    weights = [1.0 / max_n] * max_n
    log_avg = 0.0
    for n in range(1, max_n + 1):
        e_ngrams = _ngrams(e_tokens, n)
        a_ngrams = _ngrams(a_tokens, n)
        if not a_ngrams:
            return 0.0
        matches = sum(min(count, e_ngrams.get(ng, 0)) for ng, count in a_ngrams.items())
        precision_n = matches / len(a_tokens) if a_tokens else 0.0
        if precision_n == 0:
            return 0.0
        log_avg += weights[n - 1] * math.log(precision_n)
    bp = min(1.0, math.exp(1 - len(e_tokens) / len(a_tokens)))
    return bp * math.exp(log_avg)


def _ngrams(tokens: list[str], n: int) -> Counter:
    return Counter(tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1))


def semantic_similarity(expected: str, actual: str) -> float:
    e_tokens = set(expected.lower().split())
    a_tokens = set(actual.lower().split())
    if not e_tokens or not a_tokens:
        return 0.0
    return len(e_tokens & a_tokens) / len(e_tokens | a_tokens)


def hallucination_rate(expected: str, actual: str) -> float:
    a_tokens = set(actual.lower().split())
    e_tokens = set(expected.lower().split())
    if not a_tokens:
        return 0.0
    unsupported = a_tokens - e_tokens
    return len(unsupported) / len(a_tokens)
