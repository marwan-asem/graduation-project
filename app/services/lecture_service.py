from __future__ import annotations

from datetime import date, time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.database.models import Lecture, User
from app.database.repositories import Repository
from app.services.subject_service import SubjectService


class LectureService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = Repository(session)
        self.subject_service = SubjectService(session)

    def create_lecture(
        self,
        actor: User,
        subject_id: int,
        lecture_number: int,
        title: str,
        lecture_date: date,
        start_time: time,
        location: str | None = None,
    ) -> Lecture:
        self.subject_service.ensure_professor_owns_subject(actor, subject_id)
        if self.session.scalar(
            select(Lecture).where(
                Lecture.subject_id == subject_id,
                Lecture.lecture_number == lecture_number,
            )
        ):
            raise ValidationError("This lecture number already exists for the subject.")

        lecture = Lecture(
            subject_id=subject_id,
            lecture_number=lecture_number,
            title=title.strip(),
            lecture_date=lecture_date,
            start_time=start_time,
            location=(location or "").strip() or None,
            created_by_user_id=actor.id,
        )
        self.session.add(lecture)
        self.session.flush()
        return lecture

    def list_lectures_for_subject(self, actor: User, subject_id: int) -> list[Lecture]:
        self.subject_service.ensure_professor_owns_subject(actor, subject_id)
        return self.repo.list_lectures_for_subject(subject_id)
