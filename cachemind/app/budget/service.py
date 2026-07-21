from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

import redis.asyncio as redis

from app.config import settings
from app.models.schemas import (
    BudgetConfig,
    BudgetStatus,
    BudgetCreateRequest,
    BudgetUpdateRequest,
    BudgetPeriod,
    BudgetAlertLevel,
)
from app.observability import get_logger

logger = get_logger("budget_service")


class BudgetService:
    """Service for managing tenant budgets and cost controls."""

    def __init__(self, redis_url: str | None = None) -> None:
        self.redis_url = redis_url or settings.redis_url
        self._client: redis.Redis | None = None
        self._is_connected = False
        self._key_prefix = "budget"

    async def connect(self) -> None:
        try:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
            await self._client.ping()
            self._is_connected = True
            logger.info("budget_redis_connected")
        except (ConnectionError, OSError, ValueError) as e:
            logger.warning("budget_redis_unavailable", extra={"error": str(e)})

    async def disconnect(self) -> None:
        if self._client:
            try:
                await self._client.aclose()
            except Exception:
                pass
            self._client = None
            self._is_connected = False

    @property
    def client(self) -> redis.Redis:
        assert self._client is not None, "Call connect() first"
        return self._client

    def _budget_key(self, budget_id: str) -> str:
        return f"{self._key_prefix}:config:{budget_id}"

    def _usage_key(self, budget_id: str) -> str:
        return f"{self._key_prefix}:usage:{budget_id}"

    def _tenant_budgets_key(self, tenant_id: str) -> str:
        return f"{self._key_prefix}:tenant:{tenant_id}"

    def _period_key(self, tenant_id: str, period: BudgetPeriod) -> str:
        return f"{self._key_prefix}:period:{tenant_id}:{period.value}"

    async def create_budget(
        self, tenant_id: str, budget_create: BudgetCreateRequest
    ) -> BudgetConfig:
        """Create a new budget for a tenant."""
        import uuid

        budget_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        # Calculate reset time based on period
        reset_at = self._calculate_reset_time(now, budget_create.period)

        budget = BudgetConfig(
            id=budget_id,
            tenant_id=tenant_id,
            period=budget_create.period,
            limit_amount=budget_create.limit_amount,
            limit_tokens=budget_create.limit_tokens,
            warn_at_percentage=budget_create.warn_at_percentage or 0.8,
            critical_at_percentage=budget_create.critical_at_percentage or 0.95,
            enabled=True,
            created_at=now,
            updated_at=now,
        )

        if self._is_connected:
            try:
                # Store budget config
                budget_data = budget.model_dump_json()
                await self.client.set(
                    self._budget_key(budget_id), budget_data, ex=86400 * 365
                )  # 1 year TTL

                # Add to tenant's budget list
                await self.client.sadd(
                    self._tenant_budgets_key(tenant_id), budget_id
                )

                # Initialize usage tracking
                await self.client.hset(
                    self._usage_key(budget_id),
                    mapping={
                        "used_amount": "0",
                        "used_tokens": "0",
                        "reset_at": reset_at.isoformat(),
                    },
                )
                await self.client.expire(
                    self._usage_key(budget_id), 86400 * 365
                )  # 1 year TTL

                logger.info(
                    "budget_created",
                    extra={
                        "budget_id": budget_id,
                        "tenant_id": tenant_id,
                        "period": budget_create.period.value,
                    },
                )
            except Exception as e:
                logger.error("budget_create_failed", extra={"error": str(e)})
                raise

        return budget

    async def get_budget(self, budget_id: str) -> Optional[BudgetConfig]:
        """Get a budget by ID."""
        if self._is_connected:
            try:
                data = await self.client.get(self._budget_key(budget_id))
                if data:
                    return BudgetConfig.model_validate_json(data)
            except Exception as e:
                logger.warning("budget_get_failed", extra={"error": str(e)})
        return None

    async def get_tenant_budgets(self, tenant_id: str) -> List[BudgetConfig]:
        """Get all budgets for a tenant."""
        budgets = []
        if self._is_connected:
            try:
                budget_ids = await self.client.smembers(
                    self._tenant_budgets_key(tenant_id)
                )
                for budget_id in budget_ids:
                    budget = await self.get_budget(budget_id)
                    if budget:
                        budgets.append(budget)
            except Exception as e:
                logger.warning("tenant_budgets_get_failed", extra={"error": str(e)})
        return budgets

    async def update_budget(
        self, budget_id: str, budget_update: BudgetUpdateRequest
    ) -> Optional[BudgetConfig]:
        """Update an existing budget."""
        budget = await self.get_budget(budget_id)
        if not budget:
            return None

        # Update fields if provided
        update_data = budget_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(budget, field):
                setattr(budget, field, value)

        budget.updated_at = datetime.now(timezone.utc)

        if self._is_connected:
            try:
                budget_data = budget.model_dump_json()
                await self.client.set(
                    self._budget_key(budget_id), budget_data, ex=86400 * 365
                )
                logger.info(
                    "budget_updated",
                    extra={"budget_id": budget_id, "tenant_id": budget.tenant_id},
                )
            except Exception as e:
                logger.error("budget_update_failed", extra={"error": str(e)})
                raise

        return budget

    async def delete_budget(self, budget_id: str) -> bool:
        """Delete a budget."""
        budget = await self.get_budget(budget_id)
        if not budget:
            return False

        if self._is_connected:
            try:
                # Delete budget config
                await self.client.delete(self._budget_key(budget_id))
                # Remove from tenant's budget list
                await self.client.srem(
                    self._tenant_budgets_key(budget.tenant_id), budget_id
                )
                # Delete usage tracking
                await self.client.delete(self._usage_key(budget_id))

                logger.info(
                    "budget_deleted",
                    extra={"budget_id": budget_id, "tenant_id": budget.tenant_id},
                )
                return True
            except Exception as e:
                logger.error("budget_delete_failed", extra={"error": str(e)})
                raise
        return False

    async def record_usage(
        self, budget_id: str, amount_usd: float, tokens: int = 0
    ) -> BudgetStatus:
        """Record usage against a budget and return current status."""
        if self._is_connected:
            try:
                # Get current usage
                usage_data = await self.client.hgetall(self._usage_key(budget_id))
                if not usage_data:
                    # Initialize if not exists
                    used_amount = 0.0
                    used_tokens = 0
                    reset_at = datetime.now(timezone.utc)
                else:
                    used_amount = float(usage_data.get("used_amount", "0"))
                    used_tokens = int(usage_data.get("used_tokens", "0"))
                    reset_at_str = usage_data.get("reset_at")
                    reset_at = (
                        datetime.fromisoformat(reset_at_str)
                        if reset_at_str
                        else datetime.now(timezone.utc)
                    )

                # Add new usage
                used_amount += amount_usd
                used_tokens += tokens

                # Check if reset period has passed
                now = datetime.now(timezone.utc)
                if now >= reset_at:
                    # Reset usage for new period
                    used_amount = amount_usd
                    used_tokens = tokens
                    # Calculate new reset time based on budget period
                    budget = await self.get_budget(budget_id)
                    if budget:
                        reset_at = self._calculate_reset_time(now, budget.period)
                    else:
                        reset_at = now + timedelta(days=1)  # fallback to daily

                # Update usage in Redis
                await self.client.hset(
                    self._usage_key(budget_id),
                    mapping={
                        "used_amount": str(used_amount),
                        "used_tokens": str(used_tokens),
                        "reset_at": reset_at.isoformat(),
                    },
                )

                # Get budget info for status calculation
                budget = await self.get_budget(budget_id)
                if not budget:
                    # Budget was deleted, return empty status
                    return BudgetStatus(
                        budget_id=budget_id,
                        tenant_id="unknown",
                        period=BudgetPeriod.DAILY,
                        limit_amount=0.0,
                        limit_tokens=None,
                        used_amount=used_amount,
                        used_tokens=used_tokens,
                        remaining_amount=0.0,
                        remaining_tokens=None,
                        usage_percentage=0.0,
                        alert_level=BudgetAlertLevel.EXCEEDED,
                        reset_at=reset_at,
                        is_exceeded=False,
                    )

                # Calculate status
                remaining_amount = max(0, budget.limit_amount - used_amount)
                remaining_tokens = None
                if budget.limit_tokens is not None:
                    remaining_tokens = max(0, budget.limit_tokens - used_tokens)

                usage_percentage = (
                    (used_amount / budget.limit_amount * 100)
                    if budget.limit_amount > 0
                    else 0.0
                )

                # Determine alert level
                alert_level = BudgetAlertLevel.WARNING
                if usage_percentage >= (budget.critical_at_percentage * 100):
                    alert_level = BudgetAlertLevel.CRITICAL
                elif usage_percentage >= (budget.warn_at_percentage * 100):
                    alert_level = BudgetAlertLevel.WARNING
                if usage_percentage >= 100:
                    alert_level = BudgetAlertLevel.EXCEEDED

                is_exceeded = usage_percentage >= 100

                status = BudgetStatus(
                    budget_id=budget_id,
                    tenant_id=budget.tenant_id,
                    period=budget.period,
                    limit_amount=budget.limit_amount,
                    limit_tokens=budget.limit_tokens,
                    used_amount=used_amount,
                    used_tokens=used_tokens,
                    remaining_amount=remaining_amount,
                    remaining_tokens=remaining_tokens,
                    usage_percentage=usage_percentage,
                    alert_level=alert_level,
                    reset_at=reset_at,
                    is_exceeded=is_exceeded,
                )

                logger.debug(
                    "budget_usage_recorded",
                    extra={
                        "budget_id": budget_id,
                        "amount_usd": amount_usd,
                        "tokens": tokens,
                        "usage_percentage": usage_percentage,
                    },
                )

                return status
            except Exception as e:
                logger.error("budget_usage_record_failed", extra={"error": str(e)})
                # Return a safe default on error
                return BudgetStatus(
                    budget_id=budget_id,
                    tenant_id="error",
                    period=BudgetPeriod.DAILY,
                    limit_amount=0.0,
                    limit_tokens=None,
                    used_amount=0.0,
                    used_tokens=0,
                    remaining_amount=0.0,
                    remaining_tokens=None,
                    usage_percentage=0.0,
                    alert_level=BudgetAlertLevel.EXCEEDED,
                    reset_at=datetime.now(timezone.utc),
                    is_exceeded=True,
                )

        # Fallback when Redis is not connected
        return BudgetStatus(
            budget_id=budget_id,
            tenant_id="fallback",
            period=BudgetPeriod.DAILY,
            limit_amount=0.0,
            limit_tokens=None,
            used_amount=0.0,
            used_tokens=0,
            remaining_amount=0.0,
            remaining_tokens=None,
            usage_percentage=0.0,
            alert_level=BudgetAlertLevel.EXCEEDED,
            reset_at=datetime.now(timezone.utc),
            is_exceeded=True,
        )

    async def get_budget_status(self, budget_id: str) -> Optional[BudgetStatus]:
        """Get current budget status without recording usage."""
        if self._is_connected:
            try:
                # Get usage data
                usage_data = await self.client.hgetall(self._usage_key(budget_id))
                if not usage_data:
                    used_amount = 0.0
                    used_tokens = 0
                    reset_at = datetime.now(timezone.utc)
                else:
                    used_amount = float(usage_data.get("used_amount", "0"))
                    used_tokens = int(usage_data.get("used_tokens", "0"))
                    reset_at_str = usage_data.get("reset_at")
                    reset_at = (
                        datetime.fromisoformat(reset_at_str)
                        if reset_at_str
                        else datetime.now(timezone.utc)
                    )

                # Get budget config
                budget = await self.get_budget(budget_id)
                if not budget:
                    return None

                # Check if reset period has passed
                now = datetime.now(timezone.utc)
                if now >= reset_at:
                    # Reset usage for new period
                    used_amount = 0.0
                    used_tokens = 0
                    reset_at = self._calculate_reset_time(now, budget.period)
                    # Update reset time in Redis
                    await self.client.hset(
                        self._usage_key(budget_id),
                        "reset_at",
                        reset_at.isoformat(),
                    )
                    await self.client.hset(
                        self._usage_key(budget_id),
                        "used_amount",
                        "0",
                    )
                    await self.client.hset(
                        self._usage_key(budget_id),
                        "used_tokens",
                        "0",
                    )

                # Calculate status
                remaining_amount = max(0, budget.limit_amount - used_amount)
                remaining_tokens = None
                if budget.limit_tokens is not None:
                    remaining_tokens = max(0, budget.limit_tokens - used_tokens)

                usage_percentage = (
                    (used_amount / budget.limit_amount * 100)
                    if budget.limit_amount > 0
                    else 0.0
                )

                # Determine alert level
                alert_level = BudgetAlertLevel.WARNING
                if usage_percentage >= (budget.critical_at_percentage * 100):
                    alert_level = BudgetAlertLevel.CRITICAL
                elif usage_percentage >= (budget.warn_at_percentage * 100):
                    alert_level = BudgetAlertLevel.WARNING
                if usage_percentage >= 100:
                    alert_level = BudgetAlertLevel.EXCEEDED

                is_exceeded = usage_percentage >= 100

                return BudgetStatus(
                    budget_id=budget_id,
                    tenant_id=budget.tenant_id,
                    period=budget.period,
                    limit_amount=budget.limit_amount,
                    limit_tokens=budget.limit_tokens,
                    used_amount=used_amount,
                    used_tokens=used_tokens,
                    remaining_amount=remaining_amount,
                    remaining_tokens=remaining_tokens,
                    usage_percentage=usage_percentage,
                    alert_level=alert_level,
                    reset_at=reset_at,
                    is_exceeded=is_exceeded,
                )
            except Exception as e:
                logger.error("budget_status_get_failed", extra={"error": str(e)})
                return None
        return None

    def _calculate_reset_time(
        self, now: datetime, period: BudgetPeriod
    ) -> datetime:
        """Calculate the next reset time for a budget period."""
        if period == BudgetPeriod.DAILY:
            # Reset at midnight UTC
            return (now + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
        elif period == BudgetPeriod.WEEKLY:
            # Reset at Monday 00:00 UTC
            days_ahead = 0 - now.weekday()  # Monday is 0
            if days_ahead <= 0:  # Target day already happened this week
                days_ahead += 7
            return (now + timedelta(days=days_ahead)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
        elif period == BudgetPeriod.MONTHLY:
            # Reset at first day of next month 00:00 UTC
            if now.month == 12:
                return now.replace(
                    year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0
                )
            else:
                return now.replace(
                    month=now.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0
                )
        elif period == BudgetPeriod.YEARLY:
            # Reset at January 1st next year 00:00 UTC
            return now.replace(
                year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0
            )
        else:
            # Default to daily
            return (now + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )


# Global budget service instance
budget_service = BudgetService()