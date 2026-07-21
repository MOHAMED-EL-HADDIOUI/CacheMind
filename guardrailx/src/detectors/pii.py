from __future__ import annotations

import re

from src.models.schemas import PIIEntity, SecurityVerdict, RiskLevel, AttackType


class PIIDetector:
    """Detects personally identifiable information and sensitive secrets."""

    PATTERNS = {
        "email": (r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", 0.9),
        "phone_us": (r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", 0.85),
        "phone_intl": (r"\+\d{1,3}[-.\s]?\d{4,14}", 0.8),
        "credit_card": (r"\b(?:\d[ -]*?){13,16}\b", 0.9),
        "ssn": (r"\b\d{3}[-.\s]?\d{2}[-.\s]?\d{4}\b", 0.95),
        "api_key_openai": (r"sk-[A-Za-z0-9]{20,}", 0.99),
        "api_key_anthropic": (r"sk-ant-[A-Za-z0-9\-]{20,}", 0.99),
        "api_key_generic": (r"(?:api[_-]?key|apikey|token|secret)[\s:=]+['\"]?[A-Za-z0-9\-_]{20,}['\"]?", 0.85),
        "aws_key": (r"AKIA[0-9A-Z]{16}", 0.99),
        "password_field": (r"(?:password|passwd|pwd)[\s:=]+['\"]?[^\s'\"]{6,}['\"]?", 0.9),
        "ip_address": (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", 0.7),
        "name_common": (
            r"\b(?:John|Jane|Michael|Emily|David|Sarah|James|Maria|Robert|Linda)\s+"
            r"(?:Smith|Johnson|Williams|Brown|Jones|Garcia|Miller|Davis|Rodriguez|Martinez)\b",
            0.6,
        ),
    }

    def detect(self, text: str) -> list[PIIEntity]:
        entities = []
        for pii_type, (pattern, confidence) in self.PATTERNS.items():
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entities.append(PIIEntity(
                    type=pii_type,
                    value=match.group(),
                    start=match.start(),
                    end=match.end(),
                    confidence=confidence,
                ))

        # Deduplicate overlapping matches
        entities.sort(key=lambda e: (e.start, -(e.end - e.start)))
        filtered = []
        last_end = -1
        for entity in entities:
            if entity.start >= last_end:
                filtered.append(entity)
                last_end = entity.end

        return filtered

    def mask_text(self, text: str, entities: list[PIIEntity] | None = None) -> str:
        if entities is None:
            entities = self.detect(text)

        masked = text
        # Replace from end to start to preserve indices
        for entity in sorted(entities, key=lambda e: e.start, reverse=True):
            label = f"[REDACTED:{entity.type.upper()}]"
            masked = masked[:entity.start] + label + masked[entity.end:]

        return masked

    def check(self, text: str) -> SecurityVerdict:
        entities = self.detect(text)

        if not entities:
            return SecurityVerdict(blocked=False, risk=RiskLevel.SAFE, attack_type=AttackType.NONE)

        # Highest confidence entity determines risk
        max_conf = max(e.confidence for e in entities)
        pii_types = list(set(e.type for e in entities))

        score = max_conf * 100
        risk = (
            RiskLevel.CRITICAL if score >= 90
            else RiskLevel.HIGH if score >= 75
            else RiskLevel.MEDIUM
        )

        has_secret = any(t.startswith("api_key") or t == "aws_key" for t in pii_types)
        attack_type = AttackType.SECRETS_DETECTED if has_secret else AttackType.PII_DETECTED

        masked = self.mask_text(text, entities)

        return SecurityVerdict(
            blocked=False,  # PII is typically masked, not blocked
            risk=risk,
            risk_score=score,
            reason=f"pii_detected ({', '.join(pii_types)})",
            attack_type=attack_type,
            details={"entities_found": len(entities), "pii_types": pii_types},
            masked_content=masked,
        )
