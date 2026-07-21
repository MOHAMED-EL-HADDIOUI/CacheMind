from __future__ import annotations

from src.detectors.injection import InjectionDetector
from src.detectors.jailbreak import JailbreakDetector
from src.detectors.pii import PIIDetector
from src.models.schemas import SecurityVerdict, RiskLevel, AttackType


class SecurityOrchestrator:
    """Runs all security detectors and produces a combined verdict."""

    def __init__(self) -> None:
        self.injection = InjectionDetector()
        self.jailbreak = JailbreakDetector()
        self.pii = PIIDetector()

    def scan(self, text: str, *, scan_pii: bool = True) -> SecurityVerdict:
        verdicts = []

        # 1. Prompt injection
        inj = self.injection.detect(text)
        verdicts.append(inj)

        # 2. Jailbreak
        jail = self.jailbreak.detect(text)
        verdicts.append(jail)

        # 3. PII (optional)
        if scan_pii:
            pii = self.pii.check(text)
            verdicts.append(pii)

        # Combine: worst verdict wins
        combined = self._combine(verdicts)

        # If PII was found, attach masked content
        if scan_pii:
            pii_entities = self.pii.detect(text)
            if pii_entities:
                combined.masked_content = self.pii.mask_text(text, pii_entities)

        return combined

    def _combine(self, verdicts: list[SecurityVerdict]) -> SecurityVerdict:
        if not verdicts:
            return SecurityVerdict()

        # Find the most severe verdict
        severity_order = {
            RiskLevel.SAFE: 0,
            RiskLevel.LOW: 1,
            RiskLevel.MEDIUM: 2,
            RiskLevel.HIGH: 3,
            RiskLevel.CRITICAL: 4,
        }

        worst = max(verdicts, key=lambda v: severity_order.get(v.risk, 0))

        # If any verdict blocks, the combined verdict blocks
        blocked = any(v.blocked for v in verdicts)

        # Highest risk score
        risk_score = max(v.risk_score for v in verdicts)

        # Aggregate details
        all_details = {}
        for v in verdicts:
            if v.details:
                all_details.update(v.details)

        # Collect attack types
        attack_types = [v.attack_type for v in verdicts if v.attack_type != AttackType.NONE]
        primary_attack = attack_types[0] if attack_types else AttackType.NONE

        return SecurityVerdict(
            blocked=blocked,
            risk=worst.risk,
            risk_score=risk_score,
            reason=worst.reason or "all_clear",
            attack_type=primary_attack,
            details=all_details,
        )
