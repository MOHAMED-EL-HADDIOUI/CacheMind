from __future__ import annotations

import pytest

from app.quality import quality_evaluator
from app.models.schemas import QualityReport


class TestQualityEvaluator:
    def test_empty_report(self):
        quality_evaluator.reset()
        report = quality_evaluator.get_report(0.87)
        assert report.total_evaluated == 0
        assert report.current_threshold == 0.87

    def test_record_evaluation(self):
        quality_evaluator.reset()
        quality_evaluator.record_evaluation("test prompt", 0.9, True, True)
        quality_evaluator.record_evaluation("test prompt 2", 0.8, False, True)
        report = quality_evaluator.get_report(0.87)
        assert report.total_evaluated == 2

    def test_high_false_positive_raises_threshold(self):
        quality_evaluator.reset()
        # Record many false positives (was_hit=True but correct=False)
        for _ in range(20):
            quality_evaluator.record_evaluation("test", 0.88, True, False)
        for _ in range(5):
            quality_evaluator.record_evaluation("test", 0.88, True, True)
        report = quality_evaluator.get_report(0.87)
        assert report.recommended_threshold > 0.87
        assert "false positive" in report.recommendation.lower()

    def test_high_false_negative_lowers_threshold(self):
        quality_evaluator.reset()
        # Many correct misses
        for _ in range(20):
            quality_evaluator.record_evaluation("test", 0.80, False, False)
        for _ in range(20):
            quality_evaluator.record_evaluation("test", 0.90, True, True)
        report = quality_evaluator.get_report(0.87)
        assert report.recommended_threshold < 0.87

    def test_reset(self):
        quality_evaluator.record_evaluation("x", 0.9, True, True)
        quality_evaluator.reset()
        report = quality_evaluator.get_report(0.87)
        assert report.total_evaluated == 0
