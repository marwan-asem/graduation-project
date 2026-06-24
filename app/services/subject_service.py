from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ValidationError
from app.core.permissions import require_admin, require_professor
from app.database.models import Subject, User
from app.database.repositories import Repository


class SubjectService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = Repository(session)

    def create_subject(
        self, actor: User, subject_code: str, subject_name: str, professor_id: int
    ) -> Subject:
        require_admin(actor)
        if self.session.scalar(select(Subject).where(Subject.subject_code == subject_code.strip())):
            raise ValidationError("Subject code already exists.")
        professor = self.session.get(User, professor_id)
        if not professor or professor.role != "professor":
            raise ValidationError("Professor was not found.")

        subject = Subject(
            subject_code=subject_code.strip(),
            subject_name=subject_name.strip(),
            professor_id=professor_id,
        )
        self.session.add(subject)
        self.session.flush()
        return subject

    def update_subject(
        self, actor: User, subject_id: int, subject_code: str, subject_name: str, professor_id: int
    ) -> Subject:
        require_admin(actor)
        subject = self.session.get(Subject, subject_id)
        if not subject:
            raise ValidationError("Subject was not found.")
        existing = self.session.scalar(
            select(Subject).where(Subject.subject_code == subject_code.strip(), Subject.id != subject_id)
        )
        if existing:
            raise ValidationError("Subject code already exists.")
        professor = self.session.get(User, professor_id)
        if not professor or professor.role != "professor":
            raise ValidationError("Professor was not found.")

        subject.subject_code = subject_code.strip()
        subject.subject_name = subject_name.strip()
        subject.professor_id = professor_id
        self.session.flush()
        return subject

    def list_all_subjects(self, actor: User) -> list[Subject]:
        require_admin(actor)
        return self.repo.list_subjects()

    def list_professor_subjects(self, actor: User) -> list[Subject]:
        require_professor(actor)
        return self.repo.list_subjects_for_professor(actor.id)

    def ensure_professor_owns_subject(self, actor: User, subject_id: int) -> Subject:
        require_professor(actor)
        subject = self.session.get(Subject, subject_id)
        if not subject or subject.professor_id != actor.id:
            raise AuthorizationError("You cannot access this subject.")
        return subject
