"""Reusable FastAPI dependencies for request authentication and authorization."""

from uuid import UUID

from fastapi import Depends, HTTPException, status

from app.core.security import get_current_user_id
from app.services.auth_service import get_user_role


def require_admin(current_user_id: str = Depends(get_current_user_id)) -> str:
    """Reject non-admin callers before an admin route reaches its handler."""
    if get_user_role(UUID(current_user_id)) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user_id
