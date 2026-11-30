"""Small fail-closed authentication helpers for privileged API operations."""

from __future__ import annotations

import hmac
import os
from typing import Any, Dict, Optional

from fastapi import Header, HTTPException, status


async def require_operator_key(x_operator_key: Optional[str] = Header(default=None, alias="X-Operator-Key")) -> str:
    """Require a configured operator secret outside local development.

    A shared key is a migration step; production deployments should place this
    behind the organization's identity-aware gateway and map authenticated
    principals to operator roles.
    """
    expected = os.getenv("OPERATOR_API_KEY")
    production = os.getenv("ENVIRONMENT", "development").lower() == "production"
    if not expected:
        if production:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Operator authentication is not configured")
        return "local-development-operator"
    if not x_operator_key or not hmac.compare_digest(expected, x_operator_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing operator credential")
    return os.getenv("OPERATOR_ID", "operator-api-key")


async def require_admin_key(x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key")) -> bool:
    """Require an explicitly configured admin secret; never use a dev default."""
    expected = os.getenv("ADMIN_API_KEY")
    if not expected:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Admin authentication is not configured")
    if not x_admin_key or not hmac.compare_digest(expected, x_admin_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing admin credential")
    return True


async def require_session_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Validate Bearer session token created by /api/v1/auth/* endpoints.

    In production (`ENVIRONMENT=production`), unauthenticated requests are rejected (401).
    In local development/testing, returns a validated session if provided or a dev principal.
    """
    from core.studio_store import studio_store

    production = os.getenv("ENVIRONMENT", "development").lower() == "production"
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        user = studio_store.get_session_user(token)
        if user:
            return user
        if production:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session token")

    if production:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    return {"name": "Local Operator", "role": "Chief Operator Desk", "provider": "development"}
