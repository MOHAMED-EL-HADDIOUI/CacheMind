import pytest
from evalforge.src.metrics.llm_judge import LLMJudge


class TestLLMJudge:
    def test_init(self):
        j = LLMJudge()
        assert j._model == "gpt-4"

    def test_init_custom_model(self):
        j = LLMJudge(model="gpt-4o")
        assert j._model == "gpt-4o"

    def test_faithfulness_no_provider(self):
        j = LLMJudge()
        score = j.faithfulness("context", "answer")
        assert 0.0 <= score <= 1.0

    def test_answer_relevance_no_provider(self):
        j = LLMJudge()
        score = j.answer_relevance("question", "answer")
        assert 0.0 <= score <= 1.0

    def test_groundedness_no_provider(self):
        j = LLMJudge()
        score = j.groundedness("context", "answer")
        assert 0.0 <= score <= 1.0

    def test_context_precision_no_provider(self):
        j = LLMJudge()
        score = j.context_precision("context", "question")
        assert 0.0 <= score <= 1.0

    def test_context_recall_no_provider(self):
        j = LLMJudge()
        score = j.context_recall("context", "expected")
        assert 0.0 <= score <= 1.0

    def test_citation_correctness_no_citations(self):
        j = LLMJudge()
        score = j.citation_correctness("answer", [])
        assert score == 1.0

    def test_citation_correctness_with_citations(self):
        j = LLMJudge()
        score = j.citation_correctness("answer", ["cite1", "cite2"])
        assert 0.0 <= score <= 1.0

    def test_judge_error_handling(self):
        class FailingProvider:
            def generate(self, **kwargs):
                raise RuntimeError("fail")
        j = LLMJudge(provider=FailingProvider())
        score = j.faithfulness("ctx", "ans")
        assert score == 0.5
