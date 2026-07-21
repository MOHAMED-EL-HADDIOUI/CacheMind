"""
Shared Pydantic models for AI Platform SDK.
Contains models used across CacheMind, GuardRailX, and EvalForge services.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field, GenericModel


# TypeVar for generic responses
T = TypeVar('T')


# ── Common API Models ────────────────────────────────────────

class APIResponse(BaseModel, Generic[T]):
    """Standard API response wrapper."""
    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response model."""
    items: List[T]
    total: int
    page: int
    page_size: int
    pages: int

    @property
    def has_next(self) -> bool:
        return self.page < self.pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1


# ── Common Error Models ────────────────────────────────────────

class ErrorDetail(BaseModel):
    """Detailed error information."""
    code: str
    message: str
    field: Optional[str] = None
    context: Optional[dict] = None


class APIErrorResponse(BaseModel):
    """Standard error response."""
    success: bool = False
    error: ErrorDetail
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    path: Optional[str] = None


# ── Pagination & Filtering ───────────────────────────────────

class PaginationParams(BaseModel):
    """Pagination parameters."""
    page: int = 1
    page_size: int = 50

    class Config:
        schema_extra = {
            "example": {
                "page": 1,
                "page_size": 50
            }
        }


class SortOrder(str, Enum):
    """Sort order options."""
    ASC = "asc"
    DESC = "desc"


class SortParams(BaseModel):
    """Sorting parameters."""
    sort_by: Optional[str] = None
    order: SortOrder = SortOrder.ASC


# ── Common Request Models ────────────────────────────────────

class CreateResourceRequest(BaseModel):
    """Base request for creating resources."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    tags: List[str] = Field(default_factory=list)

    class Config:
        schema_extra = {
            "example": {
                "name": "example-resource",
                "description": "An example resource",
                "tags": ["example", "test"]
            }
        }


class UpdateResourceRequest(BaseModel):
    """Base request for updating resources."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    tags: Optional[List[str]] = None

    class Config:
        schema_extra = {
            "example": {
                "name": "updated-resource",
                "description": "An updated resource",
                "tags": ["updated", "modified"]
            }
        }


# ── Resource Identification ──────────────────────────────────

class ResourceIdentifier(BaseModel):
    """Standard resource identifier."""
    id: str
    name: Optional[str] = None


# ── Health & Status Models ───────────────────────────────────

class HealthStatus(str, Enum):
    """Health status values."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: HealthStatus
    version: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    services: dict[str, HealthStatus] = Field(default_factory=dict)

    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "version": "2.1.0",
                "services": {
                    "api": "healthy",
                    "database": "healthy",
                    "cache": "healthy"
                }
            }
        }


# ── Metadata Models ──────────────────────────────────────────

class ResourceMetadata(BaseModel):
    """Standard resource metadata."""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    version: int = 1
    tags: List[str] = Field(default_factory=list)

    class Config:
        schema_extra = {
            "example": {
                "created_at": "2023-01-01T00:00:00Z",
                "updated_at": "2023-01-01T00:00:00Z",
                "created_by": "user123",
                "version": 1,
                "tags": ["important", "production"]
            }
        }


# ── Common Response Envelopes ────────────────────────────────

class ListResponse(BaseModel, Generic[T]):
    """Response for list operations."""
    items: List[T]
    total: int
    limit: int
    offset: int


# ── Base Exception Classes ────────────────────────────────────

class SDKException(Exception):
    """Base exception for SDK errors."""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(SDKException):
    """Raised when validation fails."""
    def __init__(self, message: str, errors: Optional[list] = None):
        super().__init__(message, status_code=400)
        self.errors = errors or []


class AuthenticationError(SDKException):
    """Raised when authentication fails."""
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, status_code=401)


class PermissionDeniedError(SDKException):
    """Raised when user lacks permissions."""
    def __init__(self, message: str = "Permission denied"):
        super().__init__(message, status_code=403)


class ResourceNotFoundError(SDKException):
    """Raised when a resource is not found."""
    def __init__(self, resource: str = "Resource", identifier: str = ""):
        message = f"{resource} not found: {identifier}" if identifier else f"{resource} not found"
        super().__init__(message, status_code=404)


class RateLimitError(SDKException):
    """Raised when rate limit is exceeded."""
    def __init__(self, message: str = "Rate limit exceeded", retry_after: int = 60):
        super().__init__(message, status_code=429)
        self.retry_after = retry_after


# ── Utility Functions ────────────────────────────────────────

def remove_none_values(data: dict) -> dict:
    """Remove None values from a dictionary."""
    return {k: v for k, v in data.items() if v is not None}


def paginate(
    items: List[T],
    page: int = 1,
    page_size: int = 50
) -> PaginatedResponse[T]:
    """Paginate a list of items."""
    start = (page - 1) * page_size
    end = start + page_size
    paginated_items = items[start:end]

    total = len(items)
    pages = (total + page_size - 1) // page_size  # Ceiling division

    return PaginatedResponse(
        items=paginated_items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )