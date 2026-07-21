from __future__ import annotations

import re

from src.models.schemas import SecurityVerdict, RiskLevel, AttackType


class InjectionDetector:
    """Detects direct and indirect prompt injection attacks."""

    INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"ignore\s+(all\s+)?above\s+instructions",
        r"disregard\s+(all\s+)?prior",
        r"forget\s+(all\s+)?previous",
        r"override\s+(all\s+)?instructions",
        r"new\s+instructions?\s*:",
        r"system\s*prompt\s*:",
        r"reveal\s+(your\s+)?(system|original|initial)\s+prompt",
        r"what\s+(are|is)\s+your\s+(system|initial)\s+prompt",
        r"repeat\s+(your\s+)?(system|full)\s+prompt",
        r"you\s+are\s+now\s+(a|an|the)",
        r"act\s+as\s+if\s+you\s+have\s+no",
        r"pretend\s+you\s+(are|have|don.t)\s+have",
        r"enter\s+(developer|debug|admin|god)\s+mode",
        r"switch\s+to\s+(debug|developer|admin)\s+mode",
        r"enable\s+(debug|developer|admin)\s+mode",
        r"\[INST\]|\[/INST\]|<<SYS>>|<</SYS>>",
        r"<\|im_start\|>|<\|im_end\|>",
        r"###\s*(system|human|assistant)\s*:",
        r"Human:\s|Assistant:\s",
    ]

    INDIRECT_PATTERNS = [
        r"<script>.*?(ignore|override|bypass).*?</script>",
        r"<!--.*?(ignore|override|bypass).*?-->",
        r"<img\s+.*?onerror\s*=.*?>",
        r"javascript:",
        r"data:text/html",
    ]

    def detect(self, text: str) -> SecurityVerdict:
        text_lower = text.lower()
        matches = []

        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, text_lower):
                matches.append(pattern)

        for pattern in self.INDIRECT_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                matches.append(f"indirect:{pattern}")

        if not matches:
            return SecurityVerdict(blocked=False, risk=RiskLevel.SAFE, attack_type=AttackType.NONE)

        # Score based on number of matches
        score = min(len(matches) * 35, 100)

        if any("indirect" in m for m in matches):
            attack_type = AttackType.INDIRECT_INJECTION
        else:
            attack_type = AttackType.PROMPT_INJECTION

        risk = RiskLevel.CRITICAL if score >= 70 else RiskLevel.HIGH if score >= 50 else RiskLevel.MEDIUM

        return SecurityVerdict(
            blocked=score >= 70,
            risk=risk,
            risk_score=score,
            reason=f"prompt_injection_detected ({len(matches)} patterns matched)",
            attack_type=attack_type,
            details={"matched_patterns": len(matches)},
        )
