from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import AsyncGenerator

from app.analytics import analytics_store
from app.cache.semantic import SemanticCache
from app.config import settings
from app.llm.base import BaseLLMProvider
from app.metrics.prometheus import metrics
from app.middleware.error_handling import APIError, ErrorCode
from app.models.schemas import (
    ChatCompletionChoice,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    RequestLog,
    UsageInfo,
)


class LLMProxy:
    """Middleware that intercepts LLM requests and applies semantic caching.

    Supports: streaming, distributed locking, namespace isolation, cost tracking.
    """

    def __init__(self, cache: SemanticCache, llm: BaseLLMProvider) -> None:
        self.cache = cache
        self.llm = llm

    async def handle(self, request: ChatCompletionRequest):
        if request.stream:
            return await self._handle_stream(request)
        return await self._handle_non_stream(request)

    # ── Non-streaming ─────────────────────────────────────────────────

    async def _handle_non_stream(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        user_prompt = self._extract_prompt(request)
        if not user_prompt:
            return await self._forward_to_llm(request)

        start_time = time.time()

        if settings.enable_metrics:
            metrics.inc_total_requests()

        # Use distributed lock to prevent cache stampede
        entry, was_cached = await self.cache.get_or_generate(
            prompt=user_prompt,
            generate_fn=lambda: self.llm.generate(
                messages=request.messages,
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            ),
            model=request.model,
            namespace=request.namespace or "default",
            user_id=request.user_id or "",
        )

        elapsed_ms = (time.time() - start_time) * 1000

        if was_cached:
            if settings.enable_metrics:
                metrics.inc_cache_hit()
                metrics.record_tokens_saved(entry.tokens_saved)
                metrics.record_request_latency(elapsed_ms / 1000.0)  # Convert to seconds
        else:
            if settings.enable_metrics:
                metrics.inc_cache_miss()
                metrics.record_request_latency(elapsed_ms / 1000.0)

        # Log to analytics
        await analytics_store.log_request(
            RequestLog(
                request_id=f"cmpl-{uuid.uuid4().hex[:12]}",
                tenant_id=request.namespace or "",
                user_id=request.user_id or "",
                model=request.model,
                input_tokens=self.cache.estimate_tokens(user_prompt),
                output_tokens=len(entry.response.split()),
                latency_ms=round(elapsed_ms, 1),
                cache_status="hit" if was_cached else "miss",
                similarity_score=0.0,  # Would need to calculate actual similarity
                cost_saved=0.0,  # Would need to calculate actual cost saved
            )
        )

        return self._build_response(request, entry.response, cached=was_cached)

    # ── Streaming ─────────────────────────────────────────────────────

    async def _handle_stream(self, request: ChatCompletionRequest):
        user_prompt = self._extract_prompt(request)

        # Try cache first even for streaming
        if user_prompt:
            cached = await self.cache.get(
                user_prompt, request.model, request.namespace or "default"
            )
            if cached is not None:
                if settings.enable_metrics:
                    metrics.inc_cache_hit()
                    metrics.record_tokens_saved(cached.tokens_saved)
                return self._stream_cached_response(request, cached.response)

        # Cache miss → stream from LLM
        if settings.enable_metrics:
            metrics.inc_cache_miss()

        completion_id = f"cmpl-{uuid.uuid4().hex[:12]}"
        created = int(time.time())

        start_time = time.time()

        async def event_generator() -> AsyncGenerator[str, None]:
            """Real SSE event generator that forwards provider chunks immediately.

            No buffering — each token is forwarded as soon as it arrives
            from the LLM provider. Supports cancellation and timeout.
            """
            full_response_parts: list[str] = []
            stream_timeout = 120.0  # Max wait for first token + overall stream
            first_token_deadline = time.time() + 30.0

            try:
                # Initial chunk with role (required by OpenAI SSE format)
                yield _sse_event(completion_id, request.model, created, {"role": "assistant", "content": ""})

                # Stream from the provider's async generator
                async for token in self.llm.generate_stream(
                    messages=request.messages,
                    model=request.model,
                    temperature=request.temperature,
                    max_tokens=request.max_tokens,
                ):
                    if not token:
                        continue

                    # Enforce first-token deadline
                    if time.time() > first_token_deadline:
                        yield _sse_error("First token timeout exceeded.")
                        yield _sse_done()
                        return

                    full_response_parts.append(token)
                    yield _sse_event(completion_id, request.model, created, {"content": token})

                    # Reset first-token deadline after first token is received
                    first_token_deadline = float("inf")

                    # Overall stream timeout
                    if time.time() - created > stream_timeout:
                        yield _sse_error("Stream timeout exceeded.")
                        yield _sse_done()
                        return

                # Final chunk
                yield _sse_event(completion_id, request.model, created, {}, finish_reason="stop")
                yield _sse_done()

                # Cache the complete response (if streaming finished naturally)
                if user_prompt and full_response_parts:
                    complete_text = "".join(full_response_parts)
                    await self.cache.set(
                        prompt=user_prompt,
                        response=complete_text,
                        model=request.model,
                        namespace=request.namespace or "default",
                    )
                    # Record metrics for cache storage
                    if settings.enable_metrics:
                        # Calculate approximate latency
                        latency_ms = (time.time() - start_time) * 1000
                        metrics.record_request_latency(latency_ms / 1000.0)

            except asyncio.CancelledError:
                yield _sse_error("Stream cancelled by client.")
                yield _sse_done()
                return
            except Exception as e:
                yield _sse_error(str(e))
                yield _sse_done()
                return

        from starlette.responses import StreamingResponse

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    def _stream_cached_response(self, request: ChatCompletionRequest, content: str):
        """Return a cached response as a streaming response with real token spacing."""
        from starlette.responses import StreamingResponse

        completion_id = f"cmpl-{uuid.uuid4().hex[:12]}"
        created = int(time.time())

        async def event_generator():
            yield _sse_event(completion_id, request.model, created, {"role": "assistant", "content": ""})
            # If the text is short, send it all at once rather than waiting
            tokens = content.split(" ")
            if len(tokens) <= 3:
                yield _sse_event(completion_id, request.model, created, {"content": content})
            else:
                for token in tokens:
                    yield _sse_event(completion_id, request.model, created, {"content": token + " "})
                    await asyncio.sleep(0.005)
            yield _sse_event(completion_id, request.model, created, {}, finish_reason="stop")
            yield _sse_done()

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )

    # ── Helpers ───────────────────────────────────────────────────────

    async def _forward_to_llm(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        if settings.enable_metrics:
            metrics.inc_cache_miss()
        response_text = await self.llm.generate(
            messages=request.messages,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        return self._build_response(request, response_text, cached=False)

    @staticmethod
    def _extract_prompt(request: ChatCompletionRequest) -> str:
        for msg in reversed(request.messages):
            if msg.role == "user":
                return msg.content
        return ""

    @staticmethod
    def _build_response(
        request: ChatCompletionRequest,
        content: str,
        *,
        cached: bool = False,
    ) -> ChatCompletionResponse:
        completion_tokens = len(content.split())
        return ChatCompletionResponse(
            id=f"cmpl-{uuid.uuid4().hex[:12]}",
            created=int(time.time()),
            model=request.model,
            choices=[
                ChatCompletionChoice(
                    message=ChatMessage(role="assistant", content=content),
                )
            ],
            usage=UsageInfo(
                prompt_tokens=0,
                completion_tokens=completion_tokens,
                total_tokens=completion_tokens,
            ),
        )


# ── SSE helpers ──────────────────────────────────────────────────────


def _sse_event(
    completion_id: str,
    model: str,
    created: int,
    delta: dict,
    finish_reason: str | None = None,
) -> str:
    """Build an SSE data line for a streaming chunk."""
    choice: dict = {"index": 0, "delta": delta}
    if finish_reason is not None:
        choice["finish_reason"] = finish_reason
    return (
        f"data: {json.dumps({'id': completion_id, 'object': 'chat.completion.chunk', 'created': created, 'model': model, 'choices': [choice]})}\n\n"
    )


def _sse_done() -> str:
    """SSE stream terminator."""
    return "data: [DONE]\n\n"


def _sse_error(message: str) -> str:
    """SSE error event."""
    return f"data: {json.dumps({'error': {'message': message}})}\n\n"
