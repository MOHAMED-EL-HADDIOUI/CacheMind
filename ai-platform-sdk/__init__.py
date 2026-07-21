"""
AI Platform SDK Package.
"""
from __future__ import annotations

from .shared.exceptions import *
from .shared.schemas import *
from .clients.cachemind import CacheMindClient
from .clients.auth import AuthClient

__all__ = [
    # Exceptions
    "SDKException",
    "ValidationError",
    "AuthenticationError",
    "PermissionDeniedError",
    "ResourceNotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "TimeoutError",
    # Schemas
    "APIResponse",
    "PaginatedResponse",
    "ErrorDetail",
    "APIErrorResponse",
    "PaginationParams",
    "SortOrder",
    "SortParams",
    "CreateResourceRequest",
    "UpdateResourceRequest",
    "ResourceIdentifier",
    "HealthStatus",
    "HealthCheckResponse",
    "ResourceMetadata",
    "ListResponse",
    # Clients
    "CacheMindClient",
    "AuthClient",
]

# Version information
__version__ = "0.1.0"
__author__ = "AI Platform Team"
__description__ = "Shared SDK for AI Platform services"