from __future__ import annotations

from typing import Any, Optional

import httpx


class GrafanaError(Exception):
    """Base exception for grafanapy."""

    def __init__(self, message: str, *, response: Optional[httpx.Response] = None):
        super().__init__(message)
        self.response = response


class GrafanaHTTPError(GrafanaError):
    """Non-2xx response from Grafana."""

    def __init__(self, message: str, *, status_code: int, response: Optional[httpx.Response] = None):
        super().__init__(message, response=response)
        self.status_code = status_code


class AuthenticationError(GrafanaHTTPError):
    """401."""


class PermissionDeniedError(GrafanaHTTPError):
    """403."""


def raise_for_status(response: httpx.Response) -> None:
    """Like httpx.Response.raise_for_status(), but raises grafanapy exceptions."""
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code

        if status == 401:
            raise AuthenticationError(
                "Authentication failed",
                status_code=status,
                response=exc.response,
            ) from exc
        if status == 403:
            raise PermissionDeniedError(
                "Permission denied",
                status_code=status,
                response=exc.response,
            ) from exc

        message = f"Grafana HTTP error: {status}"
        try:
            body: Any = exc.response.json()
            if isinstance(body, dict) and "message" in body:
                message += f" — {body['message']}"
        except Exception:
            pass
        raise GrafanaHTTPError(message, status_code=status, response=exc.response) from exc
