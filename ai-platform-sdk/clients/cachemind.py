"""
CacheMind service client for AI Platform SDK.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..shared.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    BudgetConfig,
    BudgetStatus,
)
from .base import BaseClient


class CacheMindClient(BaseClient):
    """Client for CacheMind LLM Gateway service."""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        super().__init__(base_url, api_key, timeout)

    # ── Chat Completion ──────────────────────────────────────

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        user_id: Optional[str] = None,
        namespace: str = "default",
    ) -> ChatCompletionResponse:
        """
        Create a chat completion.

        Args:
            messages: List of message objects
            model: Model to use for completion
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream the response
            user_id: User identifier for tracking
            namespace: Namespace for multi-tenancy

        Returns:
            Chat completion response
        """
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
        }

        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if user_id is not None:
            payload["user_id"] = user_id
        if namespace != "default":
            payload["namespace"] = namespace

        response = await self.post("/v1/chat/completions", json_data=payload)
        return ChatCompletionResponse(**response)

    # ── Cache Management ───────────────────────────────────

    async def get_cache_stats(self, namespace: Optional[str] = None) -> Dict[str, Any]:
        """
        Get cache statistics.

        Args:
            namespace: Optional namespace filter

        Returns:
            Cache statistics
        """
        params = {"namespace": namespace} if namespace else {}
        response = await self.get("/v1/cache/stats", params=params)
        return response

    async def clear_cache(self, namespace: Optional[str] = None) -> Dict[str, Any]:
        """
        Clear cache entries.

        Args:
            namespace: Optional namespace to clear (None for all)

        Returns:
            Operation result
        """
        params = {"namespace": namespace} if namespace else {}
        response = await self.post("/v1/cache/clear", params=params)
        return response

    async def delete_cache_entry(self, entry_id: str) -> Dict[str, Any]:
        """
        Delete a specific cache entry.

        Args:
            entry_id: ID of entry to delete

        Returns:
            Operation result
        """
        response = await self.delete(f"/v1/cache/{entry_id}")
        return response

    async def invalidate_by_model(self, model: str) -> Dict[str, Any]:
        """
        Invalidate all cache entries for a model.

        Args:
            model: Model name to invalidate

        Returns:
            Operation result
        """
        response = await self.post("/v1/cache/invalidate/model", json_data={"model": model})
        return response

    async def cleanup_expired(self) -> Dict[str, Any]:
        """
        Remove expired cache entries.

        Returns:
            Operation result
        """
        response = await self.post("/v1/cache/cleanup")
        return response

    # ── Analytics ────────────────────────────────────────

    async def get_analytics_summary(
        self,
        model: Optional[str] = None,
        since: Optional[str] = None  # ISO timestamp
    ) -> Dict[str, Any]:
        """
        Get analytics summary.

        Args:
            model: Optional model filter
            since: Optional start time (ISO format)

        Returns:
            Analytics summary
        """
        params: Dict[str, Any] = {}
        if model:
            params["model"] = model
        if since:
            params["since"] = sven
        response = await self.get("/v1/analytics/summary", params=params)
        return response

    async def get_recent_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get recent request logs.

        Args:
            limit: Maximum number of logs to return

        Returns:
            List of log entries
        """
        response = await self.get("/v1/analytics/logs", params={"limit": str(limit)})
        return response

    # ── Budget Management ────────────────────────────────

    async def create_budget(
        self,
        tenant_id: str,
        period: str,
        limit_amount: float,
        limit_tokens: Optional[int] = None,
        warn_at_percentage: float = 0.8,
        critical_at_percentage: float = 0.95,
    ) -> BudgetConfig:
        """
        Create a new budget.

        Args:
            tenant_id: Tenant identifier
            period: Budget period (daily, weekly, monthly, yearly)
            limit_amount: Budget limit in USD
            limit_tokens: Optional token limit
            warn_at_percentage: Warning threshold (0.0 to 1.0)
            critical_at_percentage: Critical threshold (0.0 to 1.0)

        Returns:
            Created budget configuration
        """
        payload = {
            "tenant_id": tenant_id,
            "period": period,
            "limit_amount": limit_amount,
            "limit_tokens": limit_tokens,
            "warn_at_percentage": warn_at_percentage,
            "critical_at_percentage": critical_at_percentage,
        }
        response = await self.post("/budgets", json_data=payload)
        return BudgetConfig(**response)

    async def get_budget(self, budget_id: str) -> BudgetConfig:
        """
        Get a specific budget.

        Args:
            budget_id: Budget identifier

        Returns:
            Budget configuration
        """
        response = await self.get(f"/budgets/{budget_id}")
        return BudgetConfig(**response)

    async def get_tenant_budgets(self, tenant_id: str) -> List[BudgetConfig]:
        """
        Get all budgets for a tenant.

        Args:
            tenant_id: Tenant identifier

        Returns:
            List of budget configurations
        """
        response = await self.get("/budgets", params={"tenant_id": tenant_id})
        return [BudgetConfig(**budget) for budget in response]

    async def update_budget(
        self,
        budget_id: str,
        **kwargs
    ) -> BudgetConfig:
        """
        Update an existing budget.

        Args:
            budget_id: Budget identifier
            **kwargs: Fields to update (see BudgetUpdateRequest)

        Returns:
            Updated budget configuration
        """
        response = await self.put(f"/budgets/{budget_id}", json_data=kwargs)
        return BudgetConfig(**response)

    async def delete_budget(self, budget_id: str) -> Dict[str, Any]:
        """
        Delete a budget.

        Args:
            budget_id: Budget identifier

        Returns:
            Operation result
        """
        response = await self.delete(f"/budgets/{budget_id}")
        return response

    async def get_budget_status(self, budget_id: str) -> BudgetStatus:
        """
        Get current status of a budget.

        Args:
            budget_id: Budget identifier

        Returns:
            Budget status
        """
        response = await self.get(f"/budgets/{budget_id}/status")
        return BudgetStatus(**response)

    async def get_tenant_budget_summary(self, tenant_id: str) -> List[BudgetStatus]:
        """
        Get status of all budgets for a tenant.

        Args:
            tenant_id: Tenant identifier

        Returns:
            List of budget statuses
        """
        response = await self.get(f"/{tenant_id}/summary")
        return [BudgetStatus(**status) for status in response]

    # ── Health & Metrics ────────────────────────────────

    async def health_check(self) -> Dict[str, Any]:
        """
        Get service health status.

        Returns:
            Health check response
        """
        response = await self.get("/health")
        return response

    async def get_metrics(self) -> str:
        """
        Get Prometheus metrics.

        Returns:
            Metrics in Prometheus text format
        """
        response = await self.get("/v1/metrics")
        # For metrics endpoint, we return raw text
        return response.text if isinstance(response, str) else str(response)

    # ── Utility Methods ──────────────────────────────────

    async def benchmark(self, timeout: float = 60.0) -> Dict[str, Any]:
        """
        Run a performance benchmark.

        Args:
            timeout: Request timeout in seconds

        Returns:
            Benchmark results
        """
        response = await self.post("/v1/benchmark", timeout=timeout)
        return response

    async def get_quality_report(self) -> Dict[str, Any]:
        """
        Get cache quality evaluation report.

        Returns:
            Quality report
        """
        response = await self.get("/v1/quality/report")
        return response

    async def submit_quality_evaluation(
        self,
        prompt: str,
        similarity: float,
        was_hit: bool,
        correct: bool,
    ) -> Dict[str, Any]:
        """
        Submit a cache quality evaluation.

        Args:
            prompt: The prompt that was evaluated
            similarity: Similarity score (0.0 to 1.0)
            was_hit: Whether it was a cache hit
            correct: Whether the evaluation was correct

        Returns:
            Operation result
        """
        params = {
            "prompt": str(prompt),
            "similarity": str(similarity),
            "was_hit": str(was_hit).lower(),
            "correct": str(correct).lower(),
        }
        response = await self.post("/v1/quality/evaluate", params=params)
        return response