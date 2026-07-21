from __future__ import annotations

import json
from typing import Optional

from fastapi import Request, Response, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.services.budget_service import BudgetService
from app.models.schemas import ErrorCode
from app.observability import get_logger

logger = get_logger("budget_middleware")


class BudgetEnforcementMiddleware(BaseHTTPMiddleware):
    """Middleware to enforce budget limits on incoming requests."""

    def __init__(self, app, exclude_paths: Optional[list[str]] = None):
        super().__init__(app)
        self.exclude_paths = set(exclude_paths or [])
        # Always exclude health checks, docs, and budget endpoints themselves
        self.exclude_paths.update({
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/budgets",
            "/budgets/",
        })
        self.budget_service = BudgetService()

    async def dispatch(self, request: Request, call_next):
        # Skip budget enforcement for excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        # Skip budget enforcement for non-chat endpoints (for now)
        if not request.url.path.startswith("/v1/chat") and not request.url.path.endswith("/chat/completions"):
            return await call_next(request)

        # Extract tenant/user info from request
        tenant_id = self._extract_tenant_id(request)
        user_id = self._extract_user_id(request)

        if not tenant_id:
            # If we can't determine tenant, skip budget enforcement
            return await call_next(request)

        try:
            # Estimate cost of this request before processing
            estimated_cost = await self._estimate_request_cost(request)
            estimated_tokens = await self._estimate_request_tokens(request)

            # Check if this request would exceed any budget
            budget_violation = await self._check_budget_violation(
                tenant_id, estimated_cost, estimated_tokens
            )

            if budget_violation:
                # Return budget exceeded error
                error_response = {
                    "error": {
                        "code": ErrorCode.BUDGET_EXCEEDED.value,
                        "message": f"Budget exceeded for tenant {tenant_id}. "
                                  f"Limit: ${budget_violation.limit_amount:.2f}, "
                                  f"Used: ${budget_violation.used_amount:.2f}, "
                                  f"This request: ~${estimated_cost:.4f}",
                        "details": {
                            "tenant_id": tenant_id,
                            "budget_id": budget_violation.budget_id,
                            "limit_amount": budget_violation.limit_amount,
                            "used_amount": budget_violation.used_amount,
                            "estimated_request_cost": estimated_cost,
                        },
                        "request_id": getattr(request.state, "request_id", ""),
                        "timestamp": self._get_timestamp(),
                        "retryable": False,
                    }
                }
                return JSONResponse(
                    status_code=429,  # Too Many Requests
                    content=error_response
                )

            # Process the request
            response = await call_next(request)

            # After successful response, record actual usage
            # Note: In a real implementation, we'd extract actual usage from response
            # For now, we'll estimate based on the request
            if response.status_code < 400:  # Only count successful responses
                await self._record_usage(
                    tenant_id, estimated_cost, estimated_tokens
                )

            return response

        except Exception as e:
            # Log error but don't block request on budget system failure
            logger.warning(
                "budget_enforcement_error",
                extra={"error": str(e), "path": request.url.path}
            )
            return await call_next(request)

    def _extract_tenant_id(self, request: Request) -> Optional[str]:
        """Extract tenant ID from request headers or state."""
        # Try to get from headers
        tenant_id = request.headers.get("X-Tenant-ID")
        if tenant_id:
            return tenant_id

        # Try to get from state (set by auth middleware)
        if hasattr(request.state, "tenant_id"):
            return request.state.tenant_id

        # Try to get from user_id namespace mapping (simplified)
        user_id = self._extract_user_id(request)
        if user_id:
            # In a real system, you'd look up the user's tenant
            # For now, use user_id as tenant_id for simplicity
            return user_id

        return None

    def _extract_user_id(self, request: Request) -> Optional[str]:
        """Extract user ID from request."""
        # Check headers
        user_id = request.headers.get("X-User-ID")
        if user_id:
            return user_id

        # Check state (from auth middleware)
        if hasattr(request.state, "user_id"):
            return request.state.user_id

        # Check query params
        user_id = request.query_params.get("user_id")
        if user_id:
            return user_id

        return None

    async def _estimate_request_cost(self, request: Request) -> float:
        """Estimate the cost of a request before processing."""
        # This is a simplified estimation
        # In reality, you'd parse the request body to estimate tokens
        # and calculate cost based on model pricing

        # Default estimate: $0.001 per request
        return 0.001

    async def _estimate_request_tokens(self, request: Request) -> int:
        """Estimate the token usage of a request before processing."""
        # Default estimate: 100 tokens per request
        return 100

    async def _check_budget_violation(
        self, tenant_id: str, estimated_cost: float, estimated_tokens: int
    ) -> Optional[object]:
        """Check if the estimated usage would violate any budget."""
        # Get tenant's budgets
        budgets = await self.budget_service.get_tenant_budgets(tenant_id)

        for budget in budgets:
            if not budget.enabled:
                continue

            # Get current status
            status = await self.budget_service.get_budget_status(budget.id)
            if not status:
                continue

            # Check amount budget
            projected_amount = status.used_amount + estimated_cost
            if budget.limit_amount and projected_amount > budget.limit_amount:
                return status

            # Check token budget
            if budget.limit_tokens and status.used_tokens is not None:
                projected_tokens = status.used_tokens + estimated_tokens
                if projected_tokens > budget.limit_tokens:
                    return status

        return None

    async def _record_usage(
        self, tenant_id: str, cost_usd: float, tokens: int
    ) -> None:
        """Record actual usage after a successful request."""
        # For simplicity, we'll use a default budget or create one
        # In a real system, you'd have a default budget per tenant
        try:
            budgets = await self.budget_service.get_tenant_budgets(tenant_id)
            if budgets:
                # Use the first budget (or you could have logic to choose)
                budget_id = budgets[0].id
                await self.budget_service.record_usage(budget_id, cost_usd, tokens)
            else:
                # No budget exists - could create a default one or skip
                pass
        except Exception as e:
            logger.warning(
                "budget_usage_record_failed",
                extra={"error": str(e), "tenant_id": tenant_id}
            )

    def _get_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).isoformat()