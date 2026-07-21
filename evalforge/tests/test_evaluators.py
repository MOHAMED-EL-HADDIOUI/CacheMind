import pytest
from evalforge.src.evaluators.task_evaluators import (
    QAEvaluator,
    RAGEvaluator,
    ClassificationEvaluator,
    SummarizationEvaluator,
    CodeGenerationEvaluator,
    AgentEvaluator,
    EVALUATOR_MAP,
)
from evalforge.src.models.schemas import DatasetItem, EvalTaskType


def _item(**kwargs) -> DatasetItem:
    defaults = {"id": "1", "input": "test question", "expected_output": "test answer"}
    defaults.update(kwargs)
    return DatasetItem(**defaults)


class TestQAEvaluator:
    def test_perfect(self):
        ev = QAEvaluator()
        result = ev.evaluate_item(_item(), "test answer")
        assert result.passed is True
        assert result.metrics["accuracy"] == 1.0

    def test_wrong(self):
        ev = QAEvaluator()
        result = ev.evaluate_item(_item(), "wrong answer")
        assert result.passed is False

    def test_metrics_keys(self):
        ev = QAEvaluator()
        result = ev.evaluate_item(_item(), "test answer")
        assert "accuracy" in result.metrics
        assert "f1" in result.metrics
        assert "exact_match" in result.metrics


class TestRAGEvaluator:
    def test_perfect(self):
        ev = RAGEvaluator()
        result = ev.evaluate_item(_item(), "test answer", retrieved_context="test answer")
        assert result.passed is True

    def test_hallucination_detection(self):
        ev = RAGEvaluator()
        result = ev.evaluate_item(_item(), "unrelated content", retrieved_context="short")
        assert result.metrics["hallucination_rate"] > 0

    def test_metrics_keys(self):
        ev = RAGEvaluator()
        result = ev.evaluate_item(_item(), "answer", retrieved_context="context")
        assert "faithfulness" in result.metrics
        assert "answer_relevance" in result.metrics
        assert "context_precision" in result.metrics
        assert "hallucination_rate" in result.metrics


class TestClassificationEvaluator:
    def test_correct(self):
        ev = ClassificationEvaluator()
        result = ev.evaluate_item(_item(expected_output="positive"), "positive")
        assert result.passed is True

    def test_incorrect(self):
        ev = ClassificationEvaluator()
        result = ev.evaluate_item(_item(expected_output="positive"), "negative")
        assert result.passed is False


class TestSummarizationEvaluator:
    def test_basic(self):
        ev = SummarizationEvaluator()
        result = ev.evaluate_item(_item(expected_output="hello world test"), "hello world test")
        assert result.passed is True
        assert "rouge" in result.metrics

    def test_different(self):
        ev = SummarizationEvaluator()
        result = ev.evaluate_item(_item(expected_output="completely different text"), "something else")
        assert result.metrics["rouge"] < 0.5


class TestCodeGenerationEvaluator:
    def test_exact_match(self):
        ev = CodeGenerationEvaluator()
        result = ev.evaluate_item(_item(expected_output="def foo(): pass"), "def foo(): pass")
        assert result.passed is True

    def test_contains(self):
        ev = CodeGenerationEvaluator()
        result = ev.evaluate_item(
            _item(expected_output="def foo()"),
            "def foo(): pass"
        )
        assert result.passed is True

    def test_no_match(self):
        ev = CodeGenerationEvaluator()
        result = ev.evaluate_item(_item(expected_output="def foo()"), "print('hello')")
        assert result.passed is False


class TestAgentEvaluator:
    def test_basic(self):
        ev = AgentEvaluator()
        result = ev.evaluate_item(_item(), "test answer", tool_calls=["search"])
        assert result.passed is True
        assert result.metrics["tool_selection"] == 1.0

    def test_no_tools(self):
        ev = AgentEvaluator()
        result = ev.evaluate_item(_item(), "test answer", tool_calls=None)
        assert result.metrics["tool_selection"] == 0.0


class TestEvaluatorMap:
    def test_all_task_types_mapped(self):
        for tt in EvalTaskType:
            if tt in (EvalTaskType.CHAT, EvalTaskType.TOOL_CALLING, EvalTaskType.SAFETY,
                      EvalTaskType.REASONING, EvalTaskType.MATH, EvalTaskType.TRANSLATION):
                continue
            assert tt in EVALUATOR_MAP, f"Missing evaluator for {tt}"
