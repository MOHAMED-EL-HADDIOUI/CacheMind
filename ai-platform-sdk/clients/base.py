"""
Base client for AI Platform SDK.
"""
from __future__ import annotations

import abc
import json
from typing import Any, Dict, Optional, Union

import httpx

from shared.exceptions import (
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
    ResourceNotFoundError,
    SDKException,
)
from shared.schemas import APIResponse, PaginationParams


class BaseClient(abc.ABC):
    """Base client for all API services."""

    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        await self._ensure_client()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def _ensure_client(self) -> httpx.AsyncClient:
        """Ensure HTTP client is initialized."""
        if self._client is None:
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=self.timeout,
                follow_redirects=True,
            )
        return self._client

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        """Make HTTP request with error handling."""
        client = await self._ensure_client()
        url = f"{self.base_url}{endpoint}"

        try:
            response = await client.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                data=data,
                headers=headers,
            )
            return response
        except httpx.TimeoutException as exc:
            raise SDKException(f"Request timeout: {exc}", status_code=408) from exc
        except httpx.NetworkError as exc:
            raise SDKException(f"Network error: {exc}", status_code=503) from exc

    def _handle_response(self, response: httpx.Response) -> dict:
        """Handle HTTP response and raise appropriate exceptions."""
        try:
            data = response.json()
        except json.JSONDecodeError:
            data = {"message": response.text}

        if 200 <= response.status_code < 300:
            return data
        elif response.status_code == 401:
            raise AuthenticationError(
                data.get("message", "Authentication failed"),
                status_code=response.status_code,
            )
        elif response.status_code == 403:
            raise PermissionDeniedError(
                data.get("message", "Permission denied"),
                status_code=response.status_code,
            )
        elif response.status_code == 404:
            raise ResourceNotFoundError(
                resource="Resource",
                identifier=endpoint,
                status_code=response.status_code,
            )
        elif response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                data.get("message", "Rate limit exceeded"),
                retry_after=int(retry_after) if retry_after else 60,
                status_code=response.status_code,
            )
        elif response.status_code >= 500:
            raise SDKException(
                data.get("message", "Internal server error"),
                status_code=response.status_code,
            )
        else:
            raise SDKException(
                data.get("message", "Request failed"),
                status_code=response.status_code,
            )

    async def get(
        self,
        endpoint: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> dict:
        """GET request."""
        response = await self._request("GET", endpoint, params=params, headers=headers)
        return self._handle_response(response)

    async def post(
        self,
        endpoint: str,
        *,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> dict:
        """POST request."""
        response = await self._request(
            "POST", endpoint, json_data=json_data, data=data, headers=headers
        )
        return self._handle_response(response)

    async def put(
        self,
        endpoint: str,
        *,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> dict:
        """PUT request."""
        response = await self._request(
            "PUT", endpoint, json_data=json_data, data=data, headers=headers
        )
        return self._handle_response(response)

    async def delete(
        self,
        endpoint: str,
        *,
        headers: Optional[Dict[str, str]] = None,
    ) -> dict:
        """DELETE request."""
        response = await self._request("DELETE", endpoint, headers=headers)
        return self._handle_response(response)

    async def patch(
        self,
        endpoint: str,
        *,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> dict:
        """PATCH request."""
        response = await self._request(
            "PATCH", endpoint, json_data=json_data, data=data, headers=headers
        )
        return self._handle_response(response)