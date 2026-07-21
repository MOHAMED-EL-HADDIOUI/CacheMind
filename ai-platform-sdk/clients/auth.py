"""
Authentication service client for AI Platform SDK.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..shared.schemas import LoginRequest, TokenResponse, APIKeyCreate, APIKeyResponse
from .base import BaseClient


class AuthClient(BaseClient):
    """Client for authentication service."""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        super().__init__(base_url, api_key, timeout)

    # ── Authentication ──────────────────────────────────────

    async def login(self, username: str, password: str) -> TokenResponse:
        """
        Authenticate user and get access token.

        Args:
            username: Username or email
            password: Password

        Returns:
            Token response with access token
        """
        login_data = LoginRequest(username=username, password=password)
        response = await self.post("/auth/login", json_data=login_data.dict())
        return TokenResponse(**response)

    async def refresh_token(self, refresh_token: str) -> TokenResponse:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            New token response
        """
        response = await self.post(
            "/auth/refresh",
            json_data={"refresh_token": refresh_token}
        )
        return TokenResponse(**response)

    # ── API Key Management ────────────────────────────────

    async def create_api_key(
        self,
        name: str,
        scopes: List[str],
        expires_in_days: Optional[int] = None,
    ) -> APIKeyResponse:
        """
        Create a new API key.

        Args:
            name: Name for the API key
            scopes: List of permission scopes
            expires_in_days: Optional expiration in days

        Returns:
            Created API key response (includes full key)
        """
        api_key_data = APIKeyCreate(
            name=name,
            scopes=scopes,
            expires_in_days=expires_in_days
        )
        response = await self.post(
            "/auth/api-keys",
            json_data=api_key_data.dict()
        )
        return APIKeyResponse(**response)

    async def list_api_keys(self) -> List[APIKeyResponse]:
        """
        List all API keys for the authenticated user.

        Returns:
            List of API key responses
        """
        response = await self.get("/auth/api-keys")
        return [APIKeyResponse(**key) for key in response]

    async def get_api_key(self, key_id: str) -> APIKeyResponse:
        """
        Get a specific API key.

        Args:
            key_id: ID of the API key to retrieve

        Returns:
            API key response
        """
        response = await self.get(f"/auth/api-keys/{key_id}")
        return APIKeyResponse(**response)

    async def revoke_api_key(self, key_id: str) -> Dict[str, Any]:
        """
        Revoke (delete) an API key.

        Args:
            key_id: ID of the API key to revoke

        Returns:
            Operation result
        """
        response = await self.delete(f"/auth/api-keys/{key_id}")
        return response

    # ── User Management ───────────────────────────────────

    async def get_current_user(self) -> Dict[str, Any]:
        """
        Get current authenticated user information.

        Returns:
            User profile information
        """
        response = await self.get("/auth/me")
        return response

    async def update_password(
        self,
        current_password: str,
        new_password: str,
    ) -> Dict[str, Any]:
        """
        Change password for current user.

        Args:
            current_password: Current password
            new_password: New password

        Returns:
            Operation result
        """
        response = await self.post(
            "/auth/password",
            json_data={
                "current_password": current_password,
                "new_password": new_password
            }
        )
        return response