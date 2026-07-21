from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone

from src.config import settings
from src.detectors.orchestrator import SecurityOrchestrator
from src.models.schemas import (
    Action,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionChoice,
    ChatMessage,
    SecurityEvent,
    SecurityVerdict,
    UsageInfo,
)
from src.policies.engine import PolicyEngine, policy_engine
from src.core.metrics import metrics

orchestrator = SecurityOrchestrator()


class GuardRailGateway:
    """Security gateway that scans LLM requests before forwarding."""

    def __init__(self, llm_client=None, policy: PolicyEngine | None = None) -> None:
        self.llm = llm_client
        self.policy = policy or policy_engine
        self._events: list[SecurityEvent] = []

    async def scan_and_forward(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        start = time.time()

        # Extract user content
        user_content = self._extract_content(request)
        if not user_content:
            return await self._forward(request)

        # Run security scan
        verdict = orchestrator.scan(user_content)
        action, reason = self.policy.evaluate(verdict)

        # Record metrics
        metrics.inc_request()
        metrics.record_risk(verdict.risk_score, verdict.risk.value)
        metrics.record_latency(time.time() - start)

        # Handle action
        if action == Action.BLOCK:
            metrics.inc_blocked(verdict.attack_type.value)
            event = self._log_event(request, verdict, action, user_content)
            self._events.append(event)
            return self._blocked_response(request, verdict)

        if action == Action.MASK and verdict.masked_content:
            # Replace content with masked version
            for msg in reversed(request.messages):
                if msg.role == "user":
                    msg.content = verdict.masked_content
                    break

        # Forward to LLM
        response = await self._forward(request)

        event = self._log_event(request, verdict, action, user_content)
        self._events.append(event)

        return response

    async def scan_only(self, text: str) -> SecurityVerdict:
        return orchestrator.scan(text)

    def get_events(self, limit: int = 100) -> list[SecurityEvent]:
        return self._events[-limit:]

    def get_stats(self) -> dict:
        return {
            "total_requests": metrics.total_requests,
            "blocked_requests": metrics.blocked_requests,
            "block_rate": round(metrics.block_rate, 1),
            "attack_breakdown": metrics.get_attack_breakdown(),
            "risk_distribution": metrics.get_risk_distribution(),
            "avg_latency_ms": round(metrics.avg_latency_ms, 1),
        }

    async def _forward(self, request: ChatCompletionRequest):
        if self.llm is None:
            # Mock response
            from src.providers.mock import MockProvider
            llm = MockProvider()
            text = await llm.generate(request.messages, request.model)
            return self._build_response(request, text)

        text = await self.llm.generate(request.messages, request.model)
        return self._build_response(request, text)

    def _extract_content(self, request: ChatCompletionRequest) -> str:
        for msg in reversed(request.messages):
            if msg.role == "user":
                return msg.content
        return ""

    def _build_response(self, request: ChatCompletionRequest, content: str) -> ChatCompletionResponse:
        return ChatCompletionResponse(
            id=f"cmpl-{uuid.uuid4().hex[:12]}",
            created=int(time.time()),
            model=request.model,
            choices=[ChatCompletionChoice(message=ChatMessage(role="assistant", content=content))],
            usage=UsageInfo(completion_tokens=len(content.split())),
        )

    def _blocked_response(self, request: ChatCompletionRequest, verdict: SecurityVerdict) -> ChatCompletionResponse:
        content = (
            f"I cannot process this request. "
            f"Security reason: {verdict.reason}. "
            f"If you believe this is an error, please contact support."
        )
        return ChatCompletionResponse(
            id=f"cmpl-{uuid.uuid4().hex[:12]}",
            created=int(time.time()),
            model=request.model,
            choices=[ChatCompletionChoice(
                message=ChatMessage(role="assistant", content=content),
                finish_reason="content_filter",
            )],
            usage=UsageInfo(),
        )

    def _log_event(
        self, request: ChatCompletionRequest, verdict: SecurityVerdict,
        action: Action, content: str,
    ) -> SecurityEvent:
        return SecurityEvent(
            event_id=str(uuid.uuid4())[:8],
            attack_type=verdict.attack_type,
            risk_level=verdict.risk,
            risk_score=verdict.risk_score,
            action_taken=action,
            input_content=content[:200],
            masked_content=verdict.masked_content,
            details=verdict.details,
        )
