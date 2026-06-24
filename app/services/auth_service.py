from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import verify_password
from app.database.repositories import Repository
from app.database.models import User


class AuthService:
    def __init__(self, session: Session) -> None:
        self.repo = Repository(session)

    def login(self, username: str, password: str) -> User:
        user = self.repo.get_user_by_username(username.strip())
        if not user or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid username or password.")
        if not user.is_active:
            raise AuthorizationError("This account is inactive.")
        return user
