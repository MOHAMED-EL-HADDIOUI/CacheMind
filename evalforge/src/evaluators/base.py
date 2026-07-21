from __future__ import annotations

import asyncio
import random
import time
import uuid

from src.models.schemas import (
    DatasetItem, EvalReport, EvalResult, ExperimentConfig,
)


class BaseEvaluator:
    """Base evaluator that runs model inference and computes metrics."""

    def __init__(self, llm_client=None) -> None:
        self.llm = llm_client

    async def evaluate(
        self,
        config: ExperimentConfig,
        items: list[DatasetItem],
    ) -> EvalReport:
        results = []
        total_latency = 0.0
        total_tokens = 0

        for item in items:
            start = time.time()
            actual = await self._generate(config, item)
            latency = (time.time() - start) * 1000
            total_latency += latency

            metrics = {}
            for metric_name in config.metrics:
                from src.metrics.scoring import compute_metric
                metrics[metric_name] = compute_metric(
                    metric_name, item.expected_output, actual, item.context
                )

            token_count = len(actual.split())  # rough estimate
            total_tokens += token_count

            passed = all(v > 0.5 for v in metrics.values()) if metrics else True

            results.append(EvalResult(
                item_id=item.id,
                input_text=item.input,
                expected=item.expected_output,
                actual=actual,
                metrics=metrics,
                latency_ms=latency,
                tokens_used=token_count,
                passed=passed,
            ))

        total = len(items)
        passed_count = sum(1 for r in results if r.passed)

        # Aggregate metrics
        metric_scores = {}
        for metric_name in config.metrics:
            scores = [r.metrics.get(metric_name, 0) for r in results]
            metric_scores[metric_name] = round(sum(scores) / len(scores), 4) if scores else 0.0

        return EvalReport(
            experiment_id=str(uuid.uuid4())[:8],
            model=config.model,
            dataset=config.dataset_name,
            task_type=config.task_type.value,
            total_items=total,
            passed=passed_count,
            failed=total - passed_count,
            accuracy=round(passed_count / total * 100, 1) if total else 0,
            metric_scores=metric_scores,
            avg_latency_ms=round(total_latency / total, 1) if total else 0,
            total_tokens=total_tokens,
            results=results,
        )

    async def _generate(self, config: ExperimentConfig, item: DatasetItem) -> str:
        if self.llm:
            messages = []
            if config.system_prompt:
                messages.append({"role": "system", "content": config.system_prompt})
            messages.append({"role": "user", "content": item.input})
            return await self.llm.generate(messages, config.model)

        # Mock response
        await asyncio.sleep(random.uniform(0.01, 0.05))
        return item.expected_output  # Perfect answer for testing


class RAGEvaluator(BaseEvaluator):
    """Evaluator for RAG pipelines with context-aware metrics."""

    async def evaluate(
        self,
        config: ExperimentConfig,
        items: list[DatasetItem],
    ) -> EvalReport:
        rag_metrics = ["accuracy", "faithfulness", "hallucination_rate", "semantic_similarity"]
        config.metrics = rag_metrics
        return await super().evaluate(config, items)


class AgentEvaluator(BaseEvaluator):
    """Evaluator for agent workflows with tool-use metrics."""

    async def evaluate(
        self,
        config: ExperimentConfig,
        items: list[DatasetItem],
    ) -> EvalReport:
        report = await super().evaluate(config, items)

        # Add agent-specific metrics
        for result in report.results:
            result.metrics["tool_calls"] = 0.0  # Placeholder
            result.metrics["completion_rate"] = 1.0 if result.passed else 0.0

        return report
