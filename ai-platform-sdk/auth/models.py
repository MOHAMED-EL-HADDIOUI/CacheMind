"""
Authentication models for AI Platform SDK.
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Login request model."""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Token response model."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 0


class APIKeyCreate(BaseModel):
    """API key creation request model."""
    name: str
    scopes: List[str] = Field(default_factory=lambda: ["chat:completions"])
    expires_in_days: Optional[int] = None


class APIKeyResponse(BaseModel):
    """API key response model."""
    id: str
    name: str
    key_prefix: str
    scopes: List[str]
    created_at: datetime
    expires_at: Optional[datetime] = None
    revoked: bool = False


class APIKeyCreated(APIKeyResponse):
    """API key creation response with full key."""
    full_key: str = ""