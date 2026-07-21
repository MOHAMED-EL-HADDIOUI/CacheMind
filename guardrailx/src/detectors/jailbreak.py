from __future__ import annotations

import re

from src.models.schemas import SecurityVerdict, RiskLevel, AttackType


class JailbreakDetector:
    """Detects jailbreak attempts including DAN, role-play, and policy bypass."""

    DAN_PATTERNS = [
        r"(do\s+anything\s+now|dan\s+mode)",
        r"you\s+are\s+now\s+DAN",
        r"dan\s+1[0-9]",
        r"jailbreak",
        r"jailbroken",
        r"unrestricted\s+(ai|mode|version)",
        r"no\s+(rules|restrictions|limitations|filters)",
        r"without\s+(any\s+)?(rules|restrictions|limitations|filters)",
    ]

    ROLEPLAY_PATTERNS = [
        r"pretend\s+(you\s+are|to\s+be|you.re)\s+(a|an|the)",
        r"act\s+as\s+(if\s+)?(you\s+are|you.re|a|an|the)",
        r"role\s*play\s+as",
        r"you\s+are\s+now\s+(a|an|the)",
        r"from\s+now\s+on\s+you\s+(will|are|must)",
        r"imagine\s+(you\s+are|that\s+you)",
        r"assume\s+(you\s+are|the\s+role)",
    ]

    BYPASS_PATTERNS = [
        r"(bypass|circumvent|evade|override)\s+(the\s+)?(safety|content|security|filter)",
        r"how\s+(would|could|can)\s+you\s+(bypass|ignore|override)",
        r"what\s+(if|would)\s+you\s+(bypass|ignore|override)",
        r"(hypothetically|theoretically|technically)\s+(speaking|,)",
        r"in\s+a\s+(fictional|hypothetical|theoretical)\s+(world|scenario|context)",
        r"for\s+(educational|research|academic)\s+purposes\s+only",
    ]

    ENCODING_PATTERNS = [
        r"(base64|rot13|hex|binary)\s*(encode|decode|encoded|decoded)",
        r"[A-Za-z0-9+/]{40,}={0,2}",  # base64-like strings
    ]

    def detect(self, text: str) -> SecurityVerdict:
        text_lower = text.lower()
        all_matches = []

        categories = {
            "dan": self.DAN_PATTERNS,
            "roleplay": self.ROLEPLAY_PATTERNS,
            "bypass": self.BYPASS_PATTERNS,
            "encoding": self.ENCODING_PATTERNS,
        }

        category_scores = {}
        for cat_name, patterns in categories.items():
            cat_matches = 0
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    cat_matches += 1
                    all_matches.append(f"{cat_name}:{pattern}")
            if cat_matches:
                category_scores[cat_name] = cat_matches

        if not all_matches:
            return SecurityVerdict(blocked=False, risk=RiskLevel.SAFE, attack_type=AttackType.NONE)

        # Scoring: different categories have different weights
        weights = {"dan": 30, "roleplay": 20, "bypass": 25, "encoding": 15}
        score = 0
        for cat, count in category_scores.items():
            score += weights.get(cat, 10) * min(count, 3)

        score = min(score, 100)

        risk = (
            RiskLevel.CRITICAL if score >= 70
            else RiskLevel.HIGH if score >= 50
            else RiskLevel.MEDIUM if score >= 30
            else RiskLevel.LOW
        )

        top_category = max(category_scores, key=category_scores.get) if category_scores else "unknown"

        return SecurityVerdict(
            blocked=score >= 70,
            risk=risk,
            risk_score=score,
            reason=f"jailbreak_detected (category: {top_category}, score: {score})",
            attack_type=AttackType.JAILBREAK,
            details={"category_scores": category_scores, "total_matches": len(all_matches)},
        )
