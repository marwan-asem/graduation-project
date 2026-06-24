from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.database.models import AttendanceRecord, FaceTemplate, Lecture, Student, StudentSubject, User
from app.database.repositories import Repository
from app.services.subject_service import SubjectService


class AttendanceService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = Repository(session)
        self.subject_service = SubjectService(session)

    def approved_templates_for_lecture(self, actor: User, lecture_id: int) -> list[FaceTemplate]:
        lecture = self._owned_lecture(actor, lecture_id)
        return list(
            self.session.scalars(
                select(FaceTemplate)
                .join(StudentSubject, FaceTemplate.student_id == StudentSubject.student_id)
                .where(
                    StudentSubject.subject_id == lecture.subject_id,
                    FaceTemplate.status == "approved",
                )
            )
        )

    def mark_present(
        self, actor: User, lecture_id: int, student_id: int, confidence: float
    ) -> AttendanceRecord:
        self._owned_lecture(actor, lecture_id)
        if not self._student_is_enrolled_for_lecture(lecture_id, student_id):
            raise ValidationError("Student is not enrolled in this lecture subject.")

        existing = self.session.scalar(
            select(AttendanceRecord).where(
                AttendanceRecord.lecture_id == lecture_id,
                AttendanceRecord.student_id == student_id,
            )
        )
        if existing:
            return existing

        record = AttendanceRecord(
            lecture_id=lecture_id,
            student_id=student_id,
            status="present",
            recognized_at=datetime.now(),
            confidence=confidence,
        )
        self.session.add(record)
        try:
            self.session.flush()
        except IntegrityError:
            self.session.rollback()
            existing = self.session.scalar(
                select(AttendanceRecord).where(
                    AttendanceRecord.lecture_id == lecture_id,
                    AttendanceRecord.student_id == student_id,
                )
            )
            if existing:
                return existing
            raise
        return record

    def lecture_report(self, actor: User, lecture_id: int) -> dict[str, object]:
        lecture = self._owned_lecture(actor, lecture_id)
        enrolled = self.repo.list_students_for_subject(lecture.subject_id)
        records = self.repo.get_attendance(lecture_id)
        present_ids = {record.student_id for record in records}
        absent = [student for student in enrolled if student.id not in present_ids]
        return {
            "lecture": lecture,
            "present_records": records,
            "absent_students": absent,
            "enrolled_count": len(enrolled),
            "present_count": len(records),
            "absent_count": len(absent),
        }

    def subject_summary(self, actor: User, subject_id: int) -> list[dict[str, object]]:
        self.subject_service.ensure_professor_owns_subject(actor, subject_id)
        lecture_count = self.session.scalar(
            select(func.count(Lecture.id)).where(Lecture.subject_id == subject_id)
        )
        students = self.repo.list_students_for_subject(subject_id)
        rows: list[dict[str, object]] = []
        for student in students:
            present_count = self.session.scalar(
                select(func.count(AttendanceRecord.id))
                .join(Lecture, AttendanceRecord.lecture_id == Lecture.id)
                .where(Lecture.subject_id == subject_id, AttendanceRecord.student_id == student.id)
            )
            percentage = (present_count / lecture_count * 100) if lecture_count else 0
            rows.append(
                {
                    "student": student,
                    "present_count": present_count,
                    "lecture_count": lecture_count,
                    "percentage": percentage,
                }
            )
        return rows

    def _owned_lecture(self, actor: User, lecture_id: int) -> Lecture:
        lecture = self.session.get(Lecture, lecture_id)
        if not lecture:
            raise ValidationError("Lecture was not found.")
        self.subject_service.ensure_professor_owns_subject(actor, lecture.subject_id)
        return lecture

    def _student_is_enrolled_for_lecture(self, lecture_id: int, student_id: int) -> bool:
        lecture = self.session.get(Lecture, lecture_id)
        if not lecture:
            return False
        return (
            self.session.scalar(
                select(StudentSubject).where(
                    StudentSubject.subject_id == lecture.subject_id,
                    StudentSubject.student_id == student_id,
                )
            )
            is not None
        )

    def admin_basic_report(self, actor: User) -> list[AttendanceRecord]:
        if actor.role != "admin":
            raise ValidationError("Admin account is required.")
        return list(
            self.session.scalars(
                select(AttendanceRecord).order_by(AttendanceRecord.recognized_at.desc()).limit(250)
            )
        )
