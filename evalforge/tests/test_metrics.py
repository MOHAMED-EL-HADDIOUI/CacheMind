import pytest
from evalforge.src.metrics.quality import (
    accuracy,
    exact_match,
    precision,
    recall,
    f1_score,
    contains,
    rouge_l,
    bleu,
    semantic_similarity,
    hallucination_rate,
    _lcs_length,
    _ngrams,
)


class TestAccuracy:
    def test_identical(self):
        assert accuracy("hello", "hello") == 1.0

    def test_different(self):
        assert accuracy("hello", "world") == 0.0

    def test_case_insensitive(self):
        assert accuracy("Hello", "hello") == 1.0

    def test_whitespace_stripped(self):
        assert accuracy(" hello ", "hello") == 1.0

    def test_empty(self):
        assert accuracy("", "") == 1.0

    def test_partial(self):
        assert accuracy("hello world", "hello") == 0.0


class TestExactMatch:
    def test_identical(self):
        assert exact_match("hello", "hello") == 1.0

    def test_case_sensitive(self):
        assert exact_match("Hello", "hello") == 0.0

    def test_whitespace(self):
        assert exact_match("  hello  ", "hello") == 0.0

    def test_empty(self):
        assert exact_match("", "") == 1.0

    def test_different(self):
        assert exact_match("abc", "xyz") == 0.0


class TestPrecision:
    def test_perfect(self):
        assert precision("a b c", "a b c") == 1.0

    def test_partial(self):
        assert precision("a b c", "a b") == 1.0

    def test_no_overlap(self):
        assert precision("a b c", "x y z") == 0.0

    def test_empty_actual(self):
        assert precision("a b", "") == 0.0

    def test_empty_expected(self):
        assert precision("", "a b") == 0.0


class TestRecall:
    def test_perfect(self):
        assert recall("a b c", "a b c") == 1.0

    def test_partial(self):
        assert recall("a b c", "a b") == 2 / 3

    def test_no_overlap(self):
        assert recall("a b c", "x y z") == 0.0

    def test_empty_expected(self):
        assert recall("", "a b") == 0.0

    def test_empty_actual(self):
        assert recall("a b", "") == 0.0


class TestF1Score:
    def test_perfect(self):
        assert f1_score("a b c", "a b c") == 1.0

    def test_no_overlap(self):
        assert f1_score("a b c", "x y z") == 0.0

    def test_partial(self):
        result = f1_score("a b c", "a b")
        assert 0.0 < result < 1.0

    def test_empty(self):
        assert f1_score("", "") == 0.0


class TestContains:
    def test_contained(self):
        assert contains("hello", "say hello world") == 1.0

    def test_not_contained(self):
        assert contains("xyz", "hello world") == 0.0

    def test_case_insensitive(self):
        assert contains("Hello", "say hello world") == 1.0

    def test_exact(self):
        assert contains("hello", "hello") == 1.0

    def test_empty(self):
        assert contains("", "hello") == 1.0


class TestRougeL:
    def test_identical(self):
        assert rouge_l("a b c", "a b c") == 1.0

    def test_no_overlap(self):
        assert rouge_l("a b c", "x y z") == 0.0

    def test_partial(self):
        score = rouge_l("a b c d", "a b")
        assert 0.0 < score < 1.0

    def test_empty(self):
        assert rouge_l("", "") == 0.0

    def test_one_empty(self):
        assert rouge_l("a b c", "") == 0.0


class TestBleu:
    def test_identical(self):
        score = bleu("a b c", "a b c")
        assert score > 0.9

    def test_no_overlap(self):
        score = bleu("a b c", "x y z")
        assert score == 0.0

    def test_empty(self):
        score = bleu("", "")
        assert score == 0.0

    def test_partial(self):
        score = bleu("the cat sat on the mat", "the cat sat")
        assert 0.0 < score < 1.0


class TestSemanticSimilarity:
    def test_identical(self):
        assert semantic_similarity("hello world", "hello world") == 1.0

    def test_no_overlap(self):
        assert semantic_similarity("a b c", "x y z") == 0.0

    def test_partial(self):
        score = semantic_similarity("a b c d", "a b c")
        assert 0.0 < score < 1.0

    def test_empty(self):
        assert semantic_similarity("", "") == 0.0


class TestHallucinationRate:
    def test_no_hallucination(self):
        assert hallucination_rate("a b c", "a b c") == 0.0

    def test_full_hallucination(self):
        rate = hallucination_rate("a b", "x y z w")
        assert rate > 0.5

    def test_empty(self):
        assert hallucination_rate("a b", "") == 0.0


class TestLCSLength:
    def test_identical(self):
        assert _lcs_length(["a", "b", "c"], ["a", "b", "c"]) == 3

    def test_no_common(self):
        assert _lcs_length(["a", "b"], ["x", "y"]) == 0

    def test_subsequence(self):
        assert _lcs_length(["a", "b", "c"], ["a", "c"]) == 2

    def test_empty(self):
        assert _lcs_length([], ["a", "b"]) == 0

    def test_single(self):
        assert _lcs_length(["a"], ["a"]) == 1


class TestNgrams:
    def test_unigrams(self):
        result = _ngrams(["a", "b", "c"], 1)
        assert len(result) == 3

    def test_bigrams(self):
        result = _ngrams(["a", "b", "c"], 2)
        assert len(result) == 2

    def test_empty(self):
        result = _ngrams([], 1)
        assert len(result) == 0

    def test_single(self):
        result = _ngrams(["a"], 1)
        assert len(result) == 1
