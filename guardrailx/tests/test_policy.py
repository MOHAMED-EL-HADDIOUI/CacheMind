from src.policies.engine import PolicyEngine
from src.models.schemas import Policy, PolicyRule, SecurityVerdict, RiskLevel, AttackType


class TestPolicyEngine:
    def setup_method(self):
        self.engine = PolicyEngine()
        self.engine.load_default()

    def test_default_policy_loaded(self):
        policy = self.engine.get_policy("default")
        assert policy is not None
        assert len(policy.rules) > 0

    def test_injection_blocked(self):
        verdict = SecurityVerdict(
            blocked=True, risk=RiskLevel.CRITICAL, risk_score=85,
            attack_type=AttackType.PROMPT_INJECTION,
        )
        action, reason = self.engine.evaluate(verdict)
        assert action.value == "block"

    def test_jailbreak_blocked(self):
        verdict = SecurityVerdict(
            blocked=True, risk=RiskLevel.HIGH, risk_score=75,
            attack_type=AttackType.JAILBREAK,
        )
        action, _ = self.engine.evaluate(verdict)
        assert action.value == "block"

    def test_pii_masked(self):
        verdict = SecurityVerdict(
            risk=RiskLevel.HIGH, risk_score=90,
            attack_type=AttackType.PII_DETECTED,
            masked_content="Email: [REDACTED:EMAIL]",
        )
        action, _ = self.engine.evaluate(verdict)
        assert action.value == "mask"

    def test_below_threshold(self):
        verdict = SecurityVerdict(
            risk=RiskLevel.MEDIUM, risk_score=40,
            attack_type=AttackType.PROMPT_INJECTION,
        )
        action, reason = self.engine.evaluate(verdict)
        assert action.value == "allow"
        assert "below_threshold" in reason

    def test_custom_policy(self):
        policy = Policy(
            name="strict",
            rules=[PolicyRule(type="injection", action="block", threshold=30)],
        )
        self.engine.load_policy(policy)
        self.engine.set_active("strict")

        verdict = SecurityVerdict(
            risk=RiskLevel.MEDIUM, risk_score=50,
            attack_type=AttackType.PROMPT_INJECTION,
        )
        action, _ = self.engine.evaluate(verdict, "strict")
        assert action.value == "block"

    def test_no_rule_matches(self):
        verdict = SecurityVerdict(
            risk=RiskLevel.LOW, risk_score=20,
            attack_type=AttackType.NONE,
        )
        action, reason = self.engine.evaluate(verdict)
        assert action.value == "allow"
