from __future__ import annotations

import yaml
from pathlib import Path

from src.models.schemas import Policy, PolicyRule, Action, SecurityVerdict, AttackType


class PolicyEngine:
    """Evaluates security verdicts against configurable policies."""

    def __init__(self) -> None:
        self._policies: dict[str, Policy] = {}
        self._active_policy: str = "default"

    def load_policy(self, policy: Policy) -> None:
        self._policies[policy.name] = policy

    def load_yaml(self, path: str | Path) -> None:
        with open(path) as f:
            data = yaml.safe_load(f)
        policy = Policy(
            name=data.get("name", "default"),
            version=data.get("version", "1.0"),
            rules=[PolicyRule(**r) for r in data.get("rules", [])],
            enabled=data.get("enabled", True),
        )
        self.load_policy(policy)

    def load_default(self) -> None:
        self.load_policy(Policy(
            name="default",
            rules=[
                PolicyRule(type="injection", action="block", threshold=70),
                PolicyRule(type="jailbreak", action="block", threshold=70),
                PolicyRule(type="pii", action="mask"),
                PolicyRule(type="secrets", action="block", threshold=90),
            ],
        ))

    def set_active(self, name: str) -> None:
        if name in self._policies:
            self._active_policy = name

    def get_policy(self, name: str | None = None) -> Policy | None:
        return self._policies.get(name or self._active_policy)

    def evaluate(self, verdict: SecurityVerdict, policy_name: str | None = None) -> tuple[Action, str]:
        """Evaluate a security verdict against the active policy.

        Returns (action, reason).
        """
        policy = self._policies.get(policy_name or self._active_policy)
        if not policy or not policy.enabled:
            return Action.ALLOW, "no_active_policy"

        attack_type = verdict.attack_type

        # Find matching rule
        rule = self._find_rule(policy, attack_type)
        if not rule:
            # Default: allow if no rule matches
            return Action.ALLOW, "no_matching_rule"

        action = Action(rule.action)

        # Check threshold
        if rule.threshold is not None and verdict.risk_score < rule.threshold:
            return Action.ALLOW, f"below_threshold ({verdict.risk_score:.0f} < {rule.threshold})"

        reason = f"policy_{policy.name}: {rule.type} -> {rule.action}"

        # Handle mask action: include masked content
        if action == Action.MASK and verdict.masked_content:
            return action, reason

        return action, reason

    def _find_rule(self, policy: Policy, attack_type: AttackType) -> PolicyRule | None:
        type_map = {
            AttackType.PROMPT_INJECTION: "injection",
            AttackType.INDIRECT_INJECTION: "injection",
            AttackType.JAILBREAK: "jailbreak",
            AttackType.PII_DETECTED: "pii",
            AttackType.SECRETS_DETECTED: "secrets",
            AttackType.RAG_POISONING: "injection",
            AttackType.TOOL_MANIPULATION: "injection",
            AttackType.POLICY_VIOLATION: "policy",
        }

        rule_type = type_map.get(attack_type, "")

        for rule in policy.rules:
            if rule.type == rule_type:
                return rule

        return None

    def create_policy_from_yaml(self, yaml_str: str) -> Policy:
        data = yaml.safe_load(yaml_str)
        policy = Policy(
            name=data.get("name", "custom"),
            version=data.get("version", "1.0"),
            rules=[PolicyRule(**r) for r in data.get("rules", [])],
        )
        self.load_policy(policy)
        return policy


policy_engine = PolicyEngine()
