"""Standardized error handling for CacheMind API.

Provides a unified error response format used across all endpoints:

.. code-block:: json

    {
        "error": {
            "code": "CACHE_TIMEOUT",
            "message": "Cache lookup exceeded timeout.",
            "details": {"backend": "redis", "duration_ms": 5200},
            "request_id": "req_abc123",
            "timestamp": "2026-07-21T10:30:00Z",
            "retryable": true,
            "retry_after_ms": 1000
        }
    }
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


# ── Error codes ────────────────────────────────────────────────────────

class ErrorCode:
    # Cache
    CACHE_MISS = "CACHE_MISS"
    CACHE_TIMEOUT = "CACHE_TIMEOUT"
    CACHE_FULL = "CACHE_FULL"
    CACHE_BACKEND_UNAVAILABLE = "CACHE_BACKEND_UNAVAILABLE"

    # LLM
    LLM_TIMEOUT = "LLM_TIMEOUT"
    LLM_RATE_LIMITED = "LLM_RATE_LIMITED"
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE"
    LLM_INVALID_RESPONSE = "LLM_INVALID_RESPONSE"
    LLM_CONTENT_FILTERED = "LLM_CONTENT_FILTERED"

    # Auth
    AUTH_INVALID_CREDENTIALS = "AUTH_INVALID_CREDENTIALS"
    AUTH_TOKEN_EXPIRED = "AUTH_TOKEN_EXPIRED"
    AUTH_INSUFFICIENT_SCOPES = "AUTH_INSUFFICIENT_SCOPES"
    AUTH_API_KEY_REVOKED = "AUTH_API_KEY_REVOKED"

    # Budget
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"

    # Validation
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_REQUEST = "INVALID_REQUEST"
    MISSING_FIELD = "MISSING_FIELD"

    # Internal
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"

    # Streaming
    STREAM_CANCELLED = "STREAM_CANCELLED"
    STREAM_TIMEOUT = "STREAM_TIMEOUT"
    STREAM_ERROR = "STREAM_ERROR"

    # Routing
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    ALL_PROVIDERS_FAILED = "ALL_PROVIDERS_FAILED"


# ── Cache for retryability ─────────────────────────────────────────────

_RETRYABLE_CODES: set[str] = {
    ErrorCode.CACHE_TIMEOUT,
    ErrorCode.CACHE_BACKEND_UNAVAILABLE,
    ErrorCode.LLM_TIMEOUT,
    ErrorCode.LLM_RATE_LIMITED,
    ErrorCode.LLM_UNAVAILABLE,
    ErrorCode.PROVIDER_UNAVAILABLE,
    ErrorCode.ALL_PROVIDERS_FAILED,
    ErrorCode.STREAM_TIMEOUT,
    ErrorCode.STREAM_ERROR,
    ErrorCode.INTERNAL_ERROR,
    ErrorCode.SERVICE_UNAVAILABLE,
}

_RETRY_DELAYS: dict[str, int] = {
    ErrorCode.LLM_RATE_LIMITED: 5000,
    ErrorCode.CACHE_TIMEOUT: 1000,
    ErrorCode.PROVIDER_UNAVAILABLE: 2000,
}


def is_retryable(code: str) -> bool:
    return code in _RETRYABLE_CODES


def retry_after_ms(code: str) -> int | None:
    return _RETRY_DELAYS.get(code)


# ── Error response model ───────────────────────────────────────────────


class APIError(Exception):
    """Raise to return a structured error response."""

    def __init__(
        self,
        code: str,
        message: str = "",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
        request_id: str | None = None,
        retryable: bool | None = None,
        retry_after_ms: int | None = None,
    ):
        self.code = code
        self.message = message or _default_message(code)
        self.status_code = status_code
        self.details = details or {}
        self.request_id = request_id
        self.retryable = retry_after_ms is not None if retryable is None else retryable
        self.retry_after_ms = retry_after_ms or retry_after_ms(code)
        super().__init__(self.message)


def _default_message(code: str) -> str:
    messages = {
        ErrorCode.CACHE_MISS: "The requested entry was not found in cache.",
        ErrorCode.CACHE_TIMEOUT: "Cache lookup exceeded the configured timeout.",
        ErrorCode.CACHE_BACKEND_UNAVAILABLE: "The cache backend (Redis/Qdrant) is unavailable.",
        ErrorCode.LLM_TIMEOUT: "The LLM provider did not respond in time.",
        ErrorCode.LLM_RATE_LIMITED: "Rate limited by the LLM provider.",
        ErrorCode.LLM_UNAVAILABLE: "The LLM provider is currently unavailable.",
        ErrorCode.AUTH_INVALID_CREDENTIALS: "Invalid username or password.",
        ErrorCode.AUTH_TOKEN_EXPIRED: "Authentication token has expired.",
        ErrorCode.AUTH_INSUFFICIENT_SCOPES: "Insufficient permissions for this action.",
        ErrorCode.BUDGET_EXCEEDED: "Monthly budget limit exceeded.",
        ErrorCode.VALIDATION_ERROR: "Request validation failed.",
        ErrorCode.INTERNAL_ERROR: "An internal server error occurred.",
        ErrorCode.SERVICE_UNAVAILABLE: "Service is not fully initialized.",
        ErrorCode.STREAM_ERROR: "An error occurred during streaming.",
        ErrorCode.ALL_PROVIDERS_FAILED: "All LLM providers failed to respond.",
    }
    return messages.get(code, "An unexpected error occurred.")


def _status_code(code: str) -> int:
    """Default HTTP status code for an error code."""
    mapping: dict[str, int] = {
        ErrorCode.CACHE_MISS: 404,
        ErrorCode.CACHE_TIMEOUT: 504,
        ErrorCode.CACHE_BACKEND_UNAVAILABLE: 503,
        ErrorCode.LLM_TIMEOUT: 504,
        ErrorCode.LLM_RATE_LIMITED: 429,
        ErrorCode.LLM_UNAVAILABLE: 502,
        ErrorCode.AUTH_INVALID_CREDENTIALS: 401,
        ErrorCode.AUTH_TOKEN_EXPIRED: 401,
        ErrorCode.AUTH_INSUFFICIENT_SCOPES: 403,
        ErrorCode.BUDGET_EXCEEDED: 429,
        ErrorCode.VALIDATION_ERROR: 422,
        ErrorCode.INTERNAL_ERROR: 500,
        ErrorCode.SERVICE_UNAVAILABLE: 503,
        ErrorCode.STREAM_ERROR: 500,
        ErrorCode.ALL_PROVIDERS_FAILED: 502,
    }
    return mapping.get(code, 500)


# ── Build error response ───────────────────────────────────────────────


def build_error_response(
    code: str,
    message: str | None = None,
    status_code: int | None = None,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> tuple[dict[str, Any], int]:
    """Build a standardized error response dict and HTTP status code."""
    payload = {
        "error": {
            "code": code,
            "message": message or _default_message(code),
            "details": details or {},
            "request_id": request_id or "",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "retryable": is_retryable(code),
        }
    }
    if retry_delay := retry_after_ms(code):
        payload["error"]["retry_after_ms"] = retry_delay
    return payload, status_code or _status_code(code)


# ── FastAPI exception handlers ─────────────────────────────────────────


async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
    payload, sc = build_error_response(
        code=exc.code,
        message=exc.message,
        status_code=exc.status_code,
        details=exc.details,
        request_id=getattr(request.state, "request_id", None),
    )
    return JSONResponse(status_code=sc, content=payload)


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    from app.observability import get_logger

    code = ErrorCode.AUTH_INVALID_CREDENTIALS if exc.status_code == 401 else ErrorCode.INVALID_REQUEST
    if exc.status_code == 403:
        code = ErrorCode.AUTH_INSUFFICIENT_SCOPES
    elif exc.status_code == 404:
        code = ErrorCode.CACHE_MISS
    elif exc.status_code == 429:
        code = ErrorCode.RATE_LIMIT_EXCEEDED
    elif exc.status_code >= 500:
        code = ErrorCode.INTERNAL_ERROR

    get_logger("error_handler").warning(
        "http_exception",
        extra={"status": exc.status_code, "detail": str(exc.detail)},
    )

    payload, sc = build_error_response(
        code=code,
        message=str(exc.detail) if exc.status_code < 500 else None,
        status_code=exc.status_code,
        request_id=getattr(request.state, "request_id", None),
    )
    return JSONResponse(status_code=sc, content=payload)


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    payload, sc = build_error_response(
        code=ErrorCode.VALIDATION_ERROR,
        message="Request validation failed.",
        details={"errors": exc.errors()},
        request_id=getattr(request.state, "request_id", None),
    )
    return JSONResponse(status_code=sc, content=payload)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    from app.observability import get_logger

    get_logger("error_handler").exception(
        "unhandled_exception",
        extra={"path": str(request.url.path)},
    )

    payload, sc = build_error_response(
        code=ErrorCode.INTERNAL_ERROR,
        request_id=getattr(request.state, "request_id", None),
    )
    return JSONResponse(status_code=sc, content=payload)


# ── Middleware to inject request_id ─────────────────────────────────────


async def request_id_middleware(request: Request, call_next):
    """Inject a unique request_id into each request."""
    request_id = request.headers.get("X-Request-ID", f"req_{uuid.uuid4().hex[:12]}")
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
