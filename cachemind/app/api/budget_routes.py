from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import List, Optional

from app.services.budget_service import BudgetService
from app.models.schemas import (
    BudgetConfig,
    BudgetStatus,
    BudgetCreateRequest,
    BudgetUpdateRequest,
    BudgetPeriod,
    BudgetAlertLevel,
)
from app.observability import get_logger

logger = get_logger("budget_router")
router = APIRouter(prefix="/budgets", tags=["budgets"])

# Dependency to get budget service
def get_budget_service() -> BudgetService:
    return BudgetService()


@router.post("", response_model=BudgetConfig, status_code=status.HTTP_201_CREATED)
async def create_budget(
    budget_create: BudgetCreateRequest,
    tenant_id: str = Query(..., description="Tenant ID"),
    budget_service: BudgetService = Depends(get_budget_service),
):
    """Create a new budget for a tenant."""
    try:
        budget = await budget_service.create_budget(tenant_id, budget_create)
        return budget
    except Exception as e:
        logger.error("budget_creation_failed", extra={"error": str(e), "tenant_id": tenant_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create budget: {str(e)}"
        )


@router.get("", response_model=List[BudgetConfig])
async def list_budgets(
    tenant_id: str = Query(..., description="Tenant ID"),
    budget_service: BudgetService = Depends(get_budget_service),
):
    """List all budgets for a tenant."""
    try:
        budgets = await budget_service.get_tenant_budgets(tenant_id)
        return budgets
    except Exception as e:
        logger.error("budget_list_failed", extra={"error": str(e), "tenant_id": tenant_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list budgets: {str(e)}"
        )


@router.get("/{budget_id}", response_model=BudgetConfig)
async def get_budget(
    budget_id: str,
    budget_service: BudgetService = Depends(get_budget_service),
):
    """Get a specific budget by ID."""
    budget = await budget_service.get_budget(budget_id)
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Budget {budget_id} not found"
        )
    return budget


@router.get("/{budget_id}/status", response_model=BudgetStatus)
async def get_budget_status(
    budget_id: str,
    budget_service: BudgetService = Depends(get_budget_service),
):
    """Get current status of a budget."""
    status = await budget_service.get_budget_status(budget_id)
    if not status:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Budget {budget_id} not found"
        )
    return status


@router.put("/{budget_id}", response_model=BudgetConfig)
async def update_budget(
    budget_id: str,
    budget_update: BudgetUpdateRequest,
    budget_service: BudgetService = Depends(get_budget_service),
):
    """Update an existing budget."""
    try:
        budget = await budget_service.update_budget(budget_id, budget_update)
        if not budget:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Budget {budget_id} not found"
            )
        return budget
    except Exception as e:
        logger.error("budget_update_failed", extra={"error": str(e), "budget_id": budget_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update budget: {str(e)}"
        )


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(
    budget_id: str,
    budget_service: BudgetService = Depends(get_budget_service),
):
    """Delete a budget."""
    try:
        deleted = await budget_service.delete_budget(budget_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Budget {budget_id} not found"
            )
    except Exception as e:
        logger.error("budget_delete_failed", extra={"error": str(e), "budget_id": budget_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete budget: {str(e)}"
        )


@router.get("/{tenant_id}/summary", response_model=List[BudgetStatus])
async def get_tenant_budget_summary(
    tenant_id: str,
    budget_service: BudgetService = Depends(get_budget_service),
):
    """Get status of all budgets for a tenant."""
    try:
        budgets = await budget_service.get_tenant_budgets(tenant_id)
        statuses = []
        for budget in budgets:
            status = await budget_service.get_budget_status(budget.id)
            if status:
                statuses.append(status)
        return statuses
    except Exception as e:
        logger.error("budget_summary_failed", extra={"error": str(e), "tenant_id": tenant_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get budget summary: {str(e)}"
        )