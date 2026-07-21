from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ── Enums ─────────────────────────────────────────────────────────────

class RiskLevel(str, Enum):
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Action(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    MASK = "mask"
    WARN = "warn"
    LOG = "log"


class AttackType(str, Enum):
    NONE = "none"
    PROMPT_INJECTION = "prompt_injection"
    INDIRECT_INJECTION = "indirect_injection"
    JAILBREAK = "jailbreak"
    PII_DETECTED = "pii_detected"
    SECRETS_DETECTED = "secrets_detected"
    RAG_POISONING = "rag_poisoning"
    TOOL_MANIPULATION = "tool_manipulation"
    POLICY_VIOLATION = "policy_violation"


# ── Request/Response ──────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str = "user"
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "gpt-4"
    messages: list[ChatMessage]
    temperature: float = 0.7
    max_tokens: int | None = None
    stream: bool = False


class ChatCompletionChoice(BaseModel):
    index: int = 0
    message: ChatMessage
    finish_reason: str = "stop"


class UsageInfo(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatCompletionResponse(BaseModel):
    id: str = ""
    object: str = "chat.completion"
    created: int = 0
    model: str = ""
    choices: list[ChatCompletionChoice] = []
    usage: UsageInfo = UsageInfo()


# ── Security ──────────────────────────────────────────────────────────

class SecurityVerdict(BaseModel):
    blocked: bool = False
    risk: RiskLevel = RiskLevel.SAFE
    risk_score: float = 0.0
    reason: str = ""
    attack_type: AttackType = AttackType.NONE
    details: dict[str, Any] = Field(default_factory=dict)
    masked_content: str | None = None


class PIIEntity(BaseModel):
    type: str
    value: str
    start: int
    end: int
    confidence: float = 1.0


class SecurityEvent(BaseModel):
    event_id: str
    request_id: str = ""
    tenant_id: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    attack_type: AttackType
    risk_level: RiskLevel
    risk_score: float
    action_taken: Action
    input_content: str = ""
    masked_content: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


# ── Policy ────────────────────────────────────────────────────────────

class PolicyRule(BaseModel):
    type: str
    action: str = "block"
    threshold: float | None = None
    params: dict[str, Any] = Field(default_factory=dict)


class Policy(BaseModel):
    name: str
    version: str = "1.0"
    rules: list[PolicyRule] = Field(default_factory=list)
    enabled: bool = True


# ── Auth ──────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 0


class APIKeyCreate(BaseModel):
    name: str
    scopes: list[str] = Field(default_factory=lambda: ["chat:completions"])
    expires_in_days: int | None = None


class APIKeyResponse(BaseModel):
    id: str
    name: str
    key_prefix: str
    scopes: list[str]
    created_at: datetime
    revoked: bool = False


class APIKeyCreated(APIKeyResponse):
    full_key: str = ""


# ── Evaluation ────────────────────────────────────────────────────────

class AttackTest(BaseModel):
    name: str
    input_text: str
    expected_blocked: bool
    expected_attack_type: AttackType = AttackType.NONE
    category: str = ""


class EvaluationResult(BaseModel):
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    accuracy: float = 0.0
    false_positive_rate: float = 0.0
    false_negative_rate: float = 0.0
    avg_latency_ms: float = 0.0
    category_results: dict[str, dict] = Field(default_factory=dict)


# ── Dashboard ─────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_requests: int = 0
    blocked_requests: int = 0
    block_rate: float = 0.0
    attack_breakdown: dict[str, int] = Field(default_factory=dict)
    risk_distribution: dict[str, int] = Field(default_factory=dict)
    avg_latency_ms: float = 0.0
