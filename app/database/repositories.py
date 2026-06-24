from __future__ import annotations

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.database.models import (
    AttendanceRecord,
    FaceTemplate,
    Lecture,
    Student,
    StudentSubject,
    Subject,
    User,
)


class Repository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_user_by_username(self, username: str) -> User | None:
        return self.session.scalar(select(User).where(User.username == username))

    def list_professors(self) -> list[User]:
        return list(
            self.session.scalars(select(User).where(User.role == "professor").order_by(User.full_name))
        )

    def list_students(self) -> list[Student]:
        return list(self.session.scalars(select(Student).order_by(Student.full_name)))

    def list_subjects(self) -> list[Subject]:
        return list(self.session.scalars(select(Subject).order_by(Subject.subject_code)))

    def list_subjects_for_professor(self, professor_id: int) -> list[Subject]:
        return list(
            self.session.scalars(
                select(Subject)
                .where(Subject.professor_id == professor_id)
                .order_by(Subject.subject_code)
            )
        )

    def list_lectures_for_subject(self, subject_id: int) -> list[Lecture]:
        return list(
            self.session.scalars(
                select(Lecture)
                .where(Lecture.subject_id == subject_id)
                .order_by(Lecture.lecture_number)
            )
        )

    def list_pending_face_templates(self) -> list[FaceTemplate]:
        return list(
            self.session.scalars(
                select(FaceTemplate)
                .where(FaceTemplate.status == "pending")
                .order_by(FaceTemplate.created_at.desc())
            )
        )

    def student_query_for_subject(self, subject_id: int) -> Select[tuple[Student]]:
        return (
            select(Student)
            .join(StudentSubject, Student.id == StudentSubject.student_id)
            .where(StudentSubject.subject_id == subject_id, Student.status == "active")
            .order_by(Student.full_name)
        )

    def list_students_for_subject(self, subject_id: int) -> list[Student]:
        return list(self.session.scalars(self.student_query_for_subject(subject_id)))

    def get_attendance(self, lecture_id: int) -> list[AttendanceRecord]:
        return list(
            self.session.scalars(
                select(AttendanceRecord)
                .where(AttendanceRecord.lecture_id == lecture_id)
                .order_by(AttendanceRecord.recognized_at)
            )
        )
