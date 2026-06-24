from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.core.permissions import require_admin
from app.core.security import hash_password
from app.database.models import User
from app.database.repositories import Repository


class UserService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = Repository(session)

    def create_professor(
        self, actor: User, full_name: str, username: str, password: str
    ) -> User:
        require_admin(actor)
        username = username.strip()
        if self.repo.get_user_by_username(username):
            raise ValidationError("Username already exists.")
        if len(password) < 6:
            raise ValidationError("Password must contain at least 6 characters.")

        professor = User(
            full_name=full_name.strip(),
            username=username,
            password_hash=hash_password(password),
            role="professor",
            is_active=True,
        )
        self.session.add(professor)
        self.session.flush()
        return professor

    def update_professor(
        self,
        actor: User,
        professor_id: int,
        full_name: str,
        username: str,
        is_active: bool,
        new_password: str | None = None,
    ) -> User:
        require_admin(actor)
        professor = self.session.get(User, professor_id)
        if not professor or professor.role != "professor":
            raise ValidationError("Professor was not found.")

        existing = self.session.scalar(
            select(User).where(User.username == username.strip(), User.id != professor_id)
        )
        if existing:
            raise ValidationError("Username already exists.")

        professor.full_name = full_name.strip()
        professor.username = username.strip()
        professor.is_active = is_active
        if new_password:
            if len(new_password) < 6:
                raise ValidationError("Password must contain at least 6 characters.")
            professor.password_hash = hash_password(new_password)
        self.session.flush()
        return professor

    def list_professors(self, actor: User) -> list[User]:
        require_admin(actor)
        return self.repo.list_professors()
