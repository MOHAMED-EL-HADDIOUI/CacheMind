from __future__ import annotations

from typing import Any

from evalforge.src.models.schemas import DatasetItem, EvalResult, EvalTaskType
from evalforge.src.metrics.registry import compute_metric


class QAEvaluator:
    """Evaluates question-answering tasks."""

    def evaluate_item(self, item: DatasetItem, actual: str) -> EvalResult:
        metrics = {
            "accuracy": compute_metric("accuracy", item.expected_output, actual),
            "f1": compute_metric("f1", item.expected_output, actual),
            "exact_match": compute_metric("exact_match", item.expected_output, actual),
        }
        return EvalResult(
            item_id=item.id,
            input_text=item.input,
            expected=item.expected_output,
            actual=actual,
            metrics=metrics,
            passed=metrics["accuracy"] > 0.0,
        )


class RAGEvaluator:
    """Evaluates RAG pipeline quality."""

    def evaluate_item(
        self,
        item: DatasetItem,
        actual: str,
        retrieved_context: str = "",
    ) -> EvalResult:
        metrics = {
            "faithfulness": compute_metric("semantic_similarity", retrieved_context, actual),
            "answer_relevance": compute_metric("f1", item.expected_output, actual),
            "context_precision": compute_metric("contains", retrieved_context, actual),
            "hallucination_rate": compute_metric("hallucination_rate", retrieved_context, actual),
            "accuracy": compute_metric("accuracy", item.expected_output, actual),
        }
        return EvalResult(
            item_id=item.id,
            input_text=item.input,
            expected=item.expected_output,
            actual=actual,
            metrics=metrics,
            passed=metrics["accuracy"] > 0.0 and metrics["hallucination_rate"] < 0.5,
        )


class ClassificationEvaluator:
    """Evaluates classification tasks."""

    def evaluate_item(self, item: DatasetItem, actual: str) -> EvalResult:
        metrics = {
            "accuracy": compute_metric("accuracy", item.expected_output, actual),
            "exact_match": compute_metric("exact_match", item.expected_output, actual),
            "contains": compute_metric("contains", item.expected_output, actual),
        }
        return EvalResult(
            item_id=item.id,
            input_text=item.input,
            expected=item.expected_output,
            actual=actual,
            metrics=metrics,
            passed=metrics["accuracy"] > 0.0,
        )


class SummarizationEvaluator:
    """Evaluates summarization quality."""

    def evaluate_item(self, item: DatasetItem, actual: str) -> EvalResult:
        metrics = {
            "rouge": compute_metric("rouge", item.expected_output, actual),
            "f1": compute_metric("f1", item.expected_output, actual),
            "semantic_similarity": compute_metric("semantic_similarity", item.expected_output, actual),
        }
        return EvalResult(
            item_id=item.id,
            input_text=item.input,
            expected=item.expected_output,
            actual=actual,
            metrics=metrics,
            passed=metrics["rouge"] > 0.1,
        )


class CodeGenerationEvaluator:
    """Evaluates code generation tasks."""

    def evaluate_item(self, item: DatasetItem, actual: str) -> EvalResult:
        metrics = {
            "exact_match": compute_metric("exact_match", item.expected_output, actual),
            "contains": compute_metric("contains", item.expected_output, actual),
            "f1": compute_metric("f1", item.expected_output, actual),
        }
        return EvalResult(
            item_id=item.id,
            input_text=item.input,
            expected=item.expected_output,
            actual=actual,
            metrics=metrics,
            passed=metrics["exact_match"] > 0.0 or metrics["contains"] > 0.0,
        )


class AgentEvaluator:
    """Evaluates agent task completion, tool selection, and planning."""

    def evaluate_item(self, item: DatasetItem, actual: str, tool_calls: list[str] | None = None) -> EvalResult:
        metrics = {
            "accuracy": compute_metric("accuracy", item.expected_output, actual),
            "f1": compute_metric("f1", item.expected_output, actual),
            "tool_selection": 1.0 if tool_calls else 0.0,
        }
        return EvalResult(
            item_id=item.id,
            input_text=item.input,
            expected=item.expected_output,
            actual=actual,
            metrics=metrics,
            passed=metrics["accuracy"] > 0.0,
        )


EVALUATOR_MAP: dict[str, Any] = {
    EvalTaskType.QA: QAEvaluator,
    EvalTaskType.RAG: RAGEvaluator,
    EvalTaskType.CLASSIFICATION: ClassificationEvaluator,
    EvalTaskType.SUMMARIZATION: SummarizationEvaluator,
    EvalTaskType.CODE_GENERATION: CodeGenerationEvaluator,
    EvalTaskType.AGENT: AgentEvaluator,
}
