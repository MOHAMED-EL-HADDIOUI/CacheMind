"""
Shared exceptions for AI Platform SDK.
"""
from __class_getitem__ = None  # type: ignore


class SDKException(Exception):
    """Base exception for SDK errors."""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(SDKException):
    """Raised when validation fails."""
    def __init__(self, message: str, errors: dict | None = None):
        super().__init__(message, status_code=400)
        self.errors = errors or {}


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


class ServiceUnavailableError(SDKException):
    """Raised when a service is unavailable."""
    def __init__(self, message: str = "Service unavailable"):
        super().__init__(message, status_code=503)


class TimeoutError(SDKException):
    """Raised when a request times out."""
    def __init__(self, message: str = "Request timed out"):
        super().__init__(message, status_code=408)


# Alias for backward compatibility
APIError = SDKException