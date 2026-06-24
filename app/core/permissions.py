from __future__ import annotations

from app.core.exceptions import AuthorizationError
from app.database.models import User


def require_admin(user: User) -> None:
    if user.role != "admin":
        raise AuthorizationError("This action requires an admin account.")


def require_professor(user: User) -> None:
    if user.role != "professor":
        raise AuthorizationError("This action requires a professor account.")


def require_active(user: User) -> None:
    if not user.is_active:
        raise AuthorizationError("This user account is inactive.")
