from __future__ import annotations

from datetime import datetime, timezone

from app.models.schemas import QualityReport


class QualityEvaluator:
    """Evaluates cache quality and recommends threshold adjustments."""

    def __init__(self) -> None:
        self._evaluations: list[dict] = []

    def record_evaluation(
        self,
        prompt: str,
        similarity: float,
        was_hit: bool,
        correct: bool,
    ) -> None:
        self._evaluations.append(
            {
                "prompt": prompt,
                "similarity": similarity,
                "was_hit": was_hit,
                "correct": correct,
                "timestamp": datetime.now(timezone.utc),
            }
        )

    def get_report(self, current_threshold: float) -> QualityReport:
        if not self._evaluations:
            return QualityReport(
                current_threshold=current_threshold,
                recommended_threshold=current_threshold,
                false_positive_rate=0.0,
                false_negative_rate=0.0,
                total_evaluated=0,
                recommendation="No evaluations yet. Use the system to gather data.",
            )

        false_positives = sum(1 for e in self._evaluations if e["was_hit"] and not e["correct"])
        false_negatives = sum(1 for e in self._evaluations if not e["was_hit"] and not e["correct"])
        total_hits = sum(1 for e in self._evaluations if e["was_hit"])
        total_misses = sum(1 for e in self._evaluations if not e["was_hit"])

        fp_rate = false_positives / total_hits if total_hits else 0
        fn_rate = false_negatives / total_misses if total_misses else 0

        # Recommend threshold adjustment
        recommended = current_threshold
        if fp_rate > 0.1:
            recommended = min(current_threshold + 0.02, 0.99)
        elif fn_rate > 0.3 and fp_rate < 0.05:
            recommended = max(current_threshold - 0.01, 0.5)

        if fp_rate > 0.1:
            recommendation = (
                f"High false positive rate ({fp_rate:.1%}). "
                f"Consider raising threshold to {recommended:.2f}."
            )
        elif fn_rate > 0.3 and fp_rate < 0.05:
            recommendation = (
                f"High false negative rate ({fn_rate:.1%}). "
                f"Consider lowering threshold to {recommended:.2f}."
            )
        else:
            recommendation = "Cache quality is within acceptable bounds."

        return QualityReport(
            current_threshold=current_threshold,
            recommended_threshold=round(recommended, 3),
            false_positive_rate=round(fp_rate, 4),
            false_negative_rate=round(fn_rate, 4),
            total_evaluated=len(self._evaluations),
            recommendation=recommendation,
        )

    def reset(self) -> None:
        self._evaluations.clear()


quality_evaluator = QualityEvaluator()
