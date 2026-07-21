from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MetricType(str, Enum):
    ACCURACY = "accuracy"
    PRECISION = "precision"
    RECALL = "recall"
    F1 = "f1"
    EXACT_MATCH = "exact_match"
    BLEU = "bleu"
    ROUGE = "rouge"
    FAITHFULNESS = "faithfulness"
    HALLUCINATION_RATE = "hallucination_rate"
    LATENCY = "latency"
    COST = "cost"
    THROUGHPUT = "throughput"
    SEMANTIC_SIMILARITY = "semantic_similarity"
    CONTEXT_PRECISION = "context_precision"
    CONTEXT_RECALL = "context_recall"
    ANSWER_RELEVANCE = "answer_relevance"


class EvalTaskType(str, Enum):
    QA = "qa"
    CLASSIFICATION = "classification"
    RAG = "rag"
    SUMMARIZATION = "summarization"
    CODE_GENERATION = "code_generation"
    TRANSLATION = "translation"
    CHAT = "chat"
    AGENT = "agent"
    TOOL_CALLING = "tool_calling"
    SAFETY = "safety"
    REASONING = "reasoning"
    MATH = "math"


# ── Dataset ───────────────────────────────────────────────────────────

class DatasetItem(BaseModel):
    id: str = ""
    input: str
    expected_output: str = ""
    context: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    category: str = ""


class Dataset(BaseModel):
    name: str
    task_type: EvalTaskType = EvalTaskType.QA
    items: list[DatasetItem] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


# ── Evaluation ────────────────────────────────────────────────────────

class EvalResult(BaseModel):
    item_id: str = ""
    input_text: str = ""
    expected: str = ""
    actual: str = ""
    metrics: dict[str, float] = Field(default_factory=dict)
    latency_ms: float = 0.0
    tokens_used: int = 0
    cost_usd: float = 0.0
    passed: bool = True


class EvalReport(BaseModel):
    experiment_id: str = ""
    model: str = ""
    dataset: str = ""
    task_type: str = ""
    total_items: int = 0
    passed: int = 0
    failed: int = 0
    accuracy: float = 0.0
    metric_scores: dict[str, float] = Field(default_factory=dict)
    avg_latency_ms: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    results: list[EvalResult] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ── Experiment ────────────────────────────────────────────────────────

class ExperimentConfig(BaseModel):
    model: str = "gpt-4"
    temperature: float = 0.7
    max_tokens: int | None = None
    system_prompt: str = ""
    dataset_name: str = ""
    metrics: list[str] = Field(default_factory=lambda: ["accuracy"])
    task_type: EvalTaskType = EvalTaskType.QA


class Experiment(BaseModel):
    id: str
    name: str = ""
    config: ExperimentConfig
    report: EvalReport | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tags: list[str] = Field(default_factory=list)


# ── Benchmark ─────────────────────────────────────────────────────────

class BenchmarkResult(BaseModel):
    benchmark_name: str
    providers: list[str] = Field(default_factory=list)
    reports: list[EvalReport] = Field(default_factory=list)
    leaderboard: list[dict[str, Any]] = Field(default_factory=list)
    comparison: dict[str, Any] = Field(default_factory=dict)


# ── Regression ────────────────────────────────────────────────────────

class RegressionResult(BaseModel):
    baseline_id: str
    current_id: str
    metrics_changed: dict[str, dict[str, float]] = Field(default_factory=dict)
    regressions: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    summary: str = ""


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
    scopes: list[str] = Field(default_factory=lambda: ["evaluate"])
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
