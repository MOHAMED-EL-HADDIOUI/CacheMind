from __future__ import annotations

import time
from typing import Any


class LLMJudge:
    """LLM-based judge for faithfulness, relevance, groundedness, etc."""

    def __init__(self, provider: Any = None, model: str = "gpt-4"):
        self._provider = provider
        self._model = model

    def faithfulness(self, context: str, answer: str) -> float:
        prompt = (
            f"Rate how faithful the answer is to the context (0-1):\n"
            f"Context: {context}\nAnswer: {answer}\nScore:"
        )
        return self._judge(prompt)

    def answer_relevance(self, question: str, answer: str) -> float:
        prompt = (
            f"Rate how relevant the answer is to the question (0-1):\n"
            f"Question: {question}\nAnswer: {answer}\nScore:"
        )
        return self._judge(prompt)

    def groundedness(self, context: str, answer: str) -> float:
        prompt = (
            f"Rate how grounded the answer is in the context (0-1):\n"
            f"Context: {context}\nAnswer: {answer}\nScore:"
        )
        return self._judge(prompt)

    def context_precision(self, context: str, question: str) -> float:
        prompt = (
            f"Rate how precisely the context addresses the question (0-1):\n"
            f"Question: {question}\nContext: {context}\nScore:"
        )
        return self._judge(prompt)

    def context_recall(self, context: str, expected: str) -> float:
        prompt = (
            f"Rate how well the context covers the expected answer (0-1):\n"
            f"Expected: {expected}\nContext: {context}\nScore:"
        )
        return self._judge(prompt)

    def citation_correctness(self, answer: str, citations: list[str]) -> float:
        if not citations:
            return 1.0
        prompt = (
            f"Rate citation correctness (0-1):\n"
            f"Answer: {answer}\nCitations: {citations}\nScore:"
        )
        return self._judge(prompt)

    def _judge(self, prompt: str) -> float:
        if self._provider:
            try:
                response = self._provider.generate(
                    prompt=prompt,
                    model=self._model,
                    temperature=0.0,
                    max_tokens=10,
                )
                score = float(response.strip())
                return max(0.0, min(1.0, score))
            except Exception:
                return 0.5
        return 0.5
