from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, List, Optional

from pydantic import BaseModel, Field


# ── OpenAI-compatible request/response ────────────────────────

class ChatMessage(BaseModel):
    role: str = "user"
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "gpt-4"
    messages: List[ChatMessage]
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    stream: bool = False
    user_id: Optional[str] = None
    namespace: Optional[str] = None


class ChatCompletionChoice(BaseModel):
    index: int = 0
    message: ChatMessage
    finish_reason: str = "stop"


class StreamingDelta(BaseModel):
    role: Optional[str] = None
    content: Optional[str] = None


class StreamingChoice(BaseModel):
    index: int = 0
    delta: StreamingDelta
    finish_reason: Optional[str] = None


class UsageInfo(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatCompletionResponse(BaseModel):
    id: str = ""
    object: str = "chat.completion"
    created: int = 0
    model: str = ""
    choices: List[ChatCompletionChoice] = []
    usage: UsageInfo = UsageInfo()


class ChatCompletionChunk(BaseModel):
    id: str = ""
    object: str = "chat.completion.chunk"
    created: int = 0
    model: str = ""
    choices: List[StreamingChoice] = []


# ── Cache metadata ────────────────────────────────────────────

class CacheEntry(BaseModel):
    id: str
    prompt: str
    embedding: List[float] = Field(default_factory=list)
    response: str
    model: str = ""
    namespace: str = "default"
    user_id: str = ""
    keywords: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    tokens_saved: int = 0


class CacheStats(BaseModel):
    total_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    hit_rate: float = 0.0
    tokens_saved: int = 0
    estimated_saved_usd: float = 0.0
    avg_similarity_score: float = 0.0
    cache_size: int = 0
    total_entries: int = 0


class DashboardStats(BaseModel):
    total_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    hit_rate: float = 0.0
    tokens_saved: int = 0
    estimated_saved_usd: float = 0.0
    avg_similarity_score: float = 0.0
    cache_size: int = 0
    hits_over_time: List[Dict[str, Any]] = []
    savings_over_time: List[Dict[str, Any]] = []


class ClearCacheResponse(BaseModel):
    message: str
    entries_removed: int = 0


class BenchmarkResult(BaseModel):
    total_requests: int = 0
    hit_rate: float = 0.0
    llm_calls: int = 0
    cache_hits: int = 0
    llm_calls_avoided: int = 0
    estimated_cost_reduction_pct: float = 0.0
    estimated_savings_usd: float = 0.0
    latency_reduction_pct: float = 0.0
    false_hit_rate: float = 0.0
    false_miss_rate: float = 0.0


# ── Auth ────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 0


class APIKeyCreate(BaseModel):
    name: str
    scopes: List[str] = Field(default_factory=lambda: ["chat:completions"])
    expires_in_days: Optional[int] = None


class APIKeyResponse(BaseModel):
    id: str
    name: str
    key_prefix: str
    scopes: List[str]
    created_at: datetime
    expires_at: Optional[datetime] = None
    revoked: bool = False


class APIKeyCreated(APIKeyResponse):
    full_key: str = ""


# ── Tenancy ────────────────────────────────────────────────────

class Tenant(BaseModel):
    id: str
    name: str
    namespace: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    active: bool = True


# ── Analytics ──────────────────────────────────────────────────

class RequestLog(BaseModel):
    request_id: str
    tenant_id: str = ""
    user_id: str = ""
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    cache_status: str = "miss"  # "hit" | "miss" | "expired"
    similarity_score: float = 0.0
    cost_saved: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CostSummary(BaseModel):
    total_requests: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    total_savings_usd: float = 0.0
    hit_rate: float = 0.0
    avg_latency_ms: float = 0.0


# ── Budget & Cost Controls ────────────────────────────────────

class BudgetPeriod(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class BudgetAlertLevel(str, Enum):
    WARNING = "warning"
    CRITICAL = "critical"
    EXCEEDED = "exceeded"


class BudgetConfig(BaseModel):
    id: str
    tenant_id: str
    period: BudgetPeriod
    limit_amount: float  # in USD
    limit_tokens: Optional[int] = None  # optional token limit
    warn_at_percentage: float = 0.8  # warn at 80% by default
    critical_at_percentage: float = 0.95  # critical at 95% by default
    enabled: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BudgetStatus(BaseModel):
    budget_id: str
    tenant_id: str
    period: BudgetPeriod
    limit_amount: float
    limit_tokens: Optional[int]
    used_amount: float
    used_tokens: int
    remaining_amount: float
    remaining_tokens: Optional[int]
    usage_percentage: float
    alert_level: BudgetAlertLevel
    reset_at: datetime
    is_exceeded: bool


class BudgetCreateRequest(BaseModel):
    period: BudgetPeriod
    limit_amount: float
    limit_tokens: Optional[int] = None
    warn_at_percentage: Optional[float] = 0.8
    critical_at_percentage: Optional[float] = 0.95


class BudgetUpdateRequest(BaseModel):
    limit_amount: Optional[float] = None
    limit_tokens: Optional[int] = None
    warn_at_percentage: Optional[float] = None
    critical_at_percentage: Optional[float] = None
    enabled: Optional[bool] = None


# ── Provider routing ────────────────────────────────────────────

class ProviderInfo(BaseModel):
    name: str
    status: str  # "healthy", "degraded", "unhealthy"
    latency_ms: float = 0.0
    error_rate: float = 0.0


class ProviderStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


# ── Error Handling ────────────────────────────────────────────

class ErrorCode(str, Enum):
    # Cache errors
    CACHE_TIMEOUT = "CACHE_TIMEOUT"
    CACHE_BACKEND_UNAVAILABLE = "CACHE_BACKEND_UNAVAILABLE"
    CACHE_FULL = "CACHE_FULL"
    CACHE_INVALID_KEY = "CACHE_INVALID_KEY"

    # LLM errors
    LLM_TIMEOUT = "LLM_TIMEOUT"
    LLM_RATE_LIMITED = "LLM_RATE_LIMITED"
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE"
    LLM_CONTENT_FILTERED = "LLM_CONTENT_FILTERED"
    LLM_INVALID_REQUEST = "LLM_INVALID_REQUEST"
    LLM_MODEL_NOT_FOUND = "LLM_MODEL_NOT_FOUND"

    # Authentication errors
    AUTH_INVALID_CREDENTIALS = "AUTH_INVALID_CREDENTIALS"
    AUTH_TOKEN_EXPIRED = "AUTH_TOKEN_EXPIRED"
    AUTH_INVALID_TOKEN = "AUTH_INVALID_TOKEN"
    AUTH_INSUFFICIENT_SCOPES = "AUTH_INSUFFICIENT_SCOPES"
    AUTH_API_KEY_INVALID = "AUTH_API_KEY_INVALID"
    AUTH_API_KEY_EXPIRED = "AUTH_API_KEY_EXPIRED"

    # Budget and quota errors
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    REQUEST_TOO_LARGE = "REQUEST_TOO_LARGE"

    # Streaming errors
    STREAM_CANCELLED = "STREAM_CANCELLED"
    STREAM_TIMEOUT = "STREAM_TIMEOUT"
    STREAM_ERROR = "STREAM_ERROR"

    # Routing errors
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    ALL_PROVIDERS_FAILED = "ALL_PROVIDERS_FAILED"
    ROUTING_CONFIG_INVALID = "ROUTING_CONFIG_INVALID"

    # Validation errors
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_JSON = "INVALID_JSON"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"

    # Internal errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    DEPENDENCY_UNAVAILABLE = "DEPENDENCY_UNAVAILABLE"


class APIError(Exception):
    """Custom API error with structured response."""

    def __init__(
        self,
        error_code: ErrorCode,
        message: str,
        status_code: int = 400,
        details: Optional[dict] = None,
        retryable: bool = False,
        retry_after_ms: Optional[int] = None,
    ):
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        self.retryable = retryable
        self.retry_after_ms = retry_after_ms
        super().__init__(self.message)


class ErrorResponse(BaseModel):
    error: dict

    @classmethod
    def create(
        cls,
        error_code: ErrorCode,
        message: str,
        request_id: str,
        details: Optional[dict] = None,
        retryable: bool = False,
        retry_after_ms: Optional[int] = None,
    ) -> "ErrorResponse":
        from datetime import datetime, timezone
        return cls(
            error={
                "code": error_code.value,
                "message": message,
                "details": details or {},
                "request_id": request_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "retryable": retryable,
                "retry_after_ms": retry_after_ms,
            }
        )