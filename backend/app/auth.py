"""
Simple authentication for BullShip.
Uses a hardcoded admin password - suitable for hackathon/demo purposes only.
"""

import hashlib
import os
import secrets
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

# Admin credentials - must be set via environment variables
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

# In-memory session tokens (cleared on restart - fine for hackathon)
active_tokens: set[str] = set()

security = HTTPBearer(auto_error=False)


def verify_credentials(username: str, password: str) -> bool:
    """Verify username and password against hardcoded credentials."""
    return username == ADMIN_USERNAME and password == ADMIN_PASSWORD


def create_session_token() -> str:
    """Create a new session token."""
    token = secrets.token_urlsafe(32)
    active_tokens.add(token)
    return token


def invalidate_token(token: str) -> None:
    """Invalidate a session token."""
    active_tokens.discard(token)


def verify_token(token: str) -> bool:
    """Verify if a token is valid."""
    return token in active_tokens


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> str:
    """
    Dependency to verify authentication.
    Returns the username if authenticated, raises 401 otherwise.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_token(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return ADMIN_USERNAME
