from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ValidationError
from app.core.permissions import require_admin, require_professor
from app.database.models import (
    AttendanceRecord,
    FaceTemplate,
    Lecture,
    Student,
    StudentSubject,
    Subject,
    User,
)


class DashboardService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def admin_dashboard(self, actor: User) -> dict[str, object]:
        require_admin(actor)
        subject_rows = self._subject_summary()
        possible = sum(row["possible_attendance"] for row in subject_rows)
        present = sum(row["present_records"] for row in subject_rows)
        return {
            "kpis": {
                "professors": self._count(select(func.count(User.id)).where(User.role == "professor")),
                "active_students": self._count(
                    select(func.count(Student.id)).where(Student.status == "active")
                ),
                "subjects": self._count(select(func.count(Subject.id))),
                "lectures": self._count(select(func.count(Lecture.id))),
                "attendance_records": self._count(select(func.count(AttendanceRecord.id))),
                "pending_faces": self._face_count("pending"),
                "approved_faces": self._face_count("approved"),
                "rejected_faces": self._face_count("rejected"),
                "overall_attendance_percentage": self._percentage(present, possible),
            },
            "subject_summary": subject_rows,
            "most_absent_students": self._most_absent_students(limit=15),
            "recent_attendance": self._recent_attendance(limit=15),
            "face_profile_status": self._face_profile_status(),
        }

    def professor_dashboard(self, actor: User) -> dict[str, object]:
        require_professor(actor)
        subjects = list(
            self.session.scalars(
                select(Subject)
                .where(Subject.professor_id == actor.id)
                .order_by(Subject.subject_code)
            )
        )
        subject_ids = [subject.id for subject in subjects]
        subject_rows = [self._subject_summary_row(subject) for subject in subjects]
        possible = sum(row["possible_attendance"] for row in subject_rows)
        present = sum(row["present_records"] for row in subject_rows)
        low_attendance = self._student_risk_for_subjects(subject_ids, limit=15)
        return {
            "kpis": {
                "subjects": len(subjects),
                "enrolled_students": self._enrollment_count_for_subjects(subject_ids),
                "lectures": self._lecture_count_for_subjects(subject_ids),
                "attendance_records": present,
                "overall_attendance_percentage": self._percentage(present, possible),
                "low_attendance_students": len(
                    [row for row in low_attendance if row["attendance_percentage"] < 60]
                ),
            },
            "subjects": [
                {"id": subject.id, "code": subject.subject_code, "name": subject.subject_name}
                for subject in subjects
            ],
            "subject_summary": subject_rows,
            "low_attendance_students": low_attendance,
            "recent_attendance": self._recent_attendance(limit=10, subject_ids=subject_ids),
        }

    def subject_analytics(self, actor: User, subject_id: int) -> dict[str, object]:
        subject = self._allowed_subject(actor, subject_id)
        lecture_rows = self._lecture_summary(subject.id)
        student_rows = self._student_risk_for_subjects([subject.id], limit=1000)
        summary = self._subject_summary_row(subject)
        return {
            "subject": {
                "id": subject.id,
                "code": subject.subject_code,
                "name": subject.subject_name,
                "professor": subject.professor.full_name,
            },
            "kpis": summary,
            "lecture_summary": lecture_rows,
            "student_summary": student_rows,
        }

    def lecture_report(self, actor: User, lecture_id: int) -> dict[str, object]:
        lecture = self.session.get(Lecture, lecture_id)
        if not lecture:
            raise ValidationError("Lecture was not found.")
        self._allowed_subject(actor, lecture.subject_id)
        enrolled = list(
            self.session.scalars(
                select(Student)
                .join(StudentSubject, Student.id == StudentSubject.student_id)
                .where(StudentSubject.subject_id == lecture.subject_id, Student.status == "active")
                .order_by(Student.full_name)
            )
        )
        records = list(
            self.session.scalars(
                select(AttendanceRecord)
                .where(AttendanceRecord.lecture_id == lecture_id)
                .order_by(AttendanceRecord.recognized_at)
            )
        )
        present_ids = {record.student_id for record in records}
        present = [
            {
                "student_code": record.student.student_code,
                "student_name": record.student.full_name,
                "department": record.student.department,
                "time": record.recognized_at.strftime("%Y-%m-%d %H:%M"),
                "confidence": record.confidence,
            }
            for record in records
        ]
        absent = [
            {
                "student_code": student.student_code,
                "student_name": student.full_name,
                "department": student.department,
                "group": student.group_name,
            }
            for student in enrolled
            if student.id not in present_ids
        ]
        return {
            "lecture": {
                "id": lecture.id,
                "number": lecture.lecture_number,
                "title": lecture.title,
                "date": lecture.lecture_date.isoformat(),
                "start_time": lecture.start_time.strftime("%H:%M"),
                "location": lecture.location or "",
                "subject_code": lecture.subject.subject_code,
                "subject_name": lecture.subject.subject_name,
            },
            "present": present,
            "absent": absent,
            "present_count": len(present),
            "absent_count": len(absent),
            "enrolled_count": len(enrolled),
            "attendance_percentage": self._percentage(len(present), len(enrolled)),
        }

    def _subject_summary(self) -> list[dict[str, object]]:
        return [
            self._subject_summary_row(subject)
            for subject in self.session.scalars(select(Subject).order_by(Subject.subject_code))
        ]

    def _subject_summary_row(self, subject: Subject) -> dict[str, object]:
        students = self._count(
            select(func.count(StudentSubject.id)).where(StudentSubject.subject_id == subject.id)
        )
        lectures = self._count(select(func.count(Lecture.id)).where(Lecture.subject_id == subject.id))
        present = self._count(
            select(func.count(AttendanceRecord.id))
            .join(Lecture, AttendanceRecord.lecture_id == Lecture.id)
            .where(Lecture.subject_id == subject.id)
        )
        possible = students * lectures
        return {
            "subject_id": subject.id,
            "subject_code": subject.subject_code,
            "subject_name": subject.subject_name,
            "professor": subject.professor.full_name,
            "students": students,
            "lectures": lectures,
            "present_records": present,
            "possible_attendance": possible,
            "attendance_percentage": self._percentage(present, possible),
        }

    def _lecture_summary(self, subject_id: int) -> list[dict[str, object]]:
        enrolled = self._count(
            select(func.count(StudentSubject.id)).where(StudentSubject.subject_id == subject_id)
        )
        rows: list[dict[str, object]] = []
        lectures = self.session.scalars(
            select(Lecture).where(Lecture.subject_id == subject_id).order_by(Lecture.lecture_number)
        )
        for lecture in lectures:
            present = self._count(
                select(func.count(AttendanceRecord.id)).where(AttendanceRecord.lecture_id == lecture.id)
            )
            absent = max(0, enrolled - present)
            rows.append(
                {
                    "lecture_id": lecture.id,
                    "lecture_number": lecture.lecture_number,
                    "title": lecture.title,
                    "date": lecture.lecture_date.isoformat(),
                    "present": present,
                    "absent": absent,
                    "attendance_percentage": self._percentage(present, enrolled),
                }
            )
        return rows

    def _most_absent_students(self, limit: int) -> list[dict[str, object]]:
        rows = self._student_risk_for_subjects(None, limit=10_000)
        rows.sort(key=lambda row: (row["absent"], row["expected"]), reverse=True)
        return rows[:limit]

    def _student_risk_for_subjects(
        self, subject_ids: list[int] | None, limit: int
    ) -> list[dict[str, object]]:
        student_query = select(Student).where(Student.status == "active").order_by(Student.full_name)
        if subject_ids is not None:
            if not subject_ids:
                return []
            student_query = (
                student_query.join(StudentSubject, Student.id == StudentSubject.student_id)
                .where(StudentSubject.subject_id.in_(subject_ids))
                .distinct()
            )
        rows: list[dict[str, object]] = []
        for student in self.session.scalars(student_query):
            enrolled_subject_ids = [
                enrollment.subject_id
                for enrollment in student.enrollments
                if subject_ids is None or enrollment.subject_id in subject_ids
            ]
            if not enrolled_subject_ids:
                continue
            expected = self._count(
                select(func.count(Lecture.id)).where(Lecture.subject_id.in_(enrolled_subject_ids))
            )
            present = self._count(
                select(func.count(AttendanceRecord.id))
                .join(Lecture, AttendanceRecord.lecture_id == Lecture.id)
                .where(
                    AttendanceRecord.student_id == student.id,
                    Lecture.subject_id.in_(enrolled_subject_ids),
                )
            )
            rows.append(
                {
                    "student_id": student.id,
                    "student_code": student.student_code,
                    "student_name": student.full_name,
                    "department": student.department,
                    "expected": expected,
                    "present": present,
                    "absent": max(0, expected - present),
                    "attendance_percentage": self._percentage(present, expected),
                }
            )
        rows.sort(key=lambda row: (row["attendance_percentage"], -row["absent"]))
        return rows[:limit]

    def _recent_attendance(
        self, limit: int, subject_ids: list[int] | None = None
    ) -> list[dict[str, object]]:
        statement = (
            select(AttendanceRecord)
            .join(Lecture, AttendanceRecord.lecture_id == Lecture.id)
            .order_by(AttendanceRecord.recognized_at.desc())
        )
        if subject_ids is not None:
            if not subject_ids:
                return []
            statement = statement.where(Lecture.subject_id.in_(subject_ids))
        statement = statement.limit(limit)
        records = self.session.scalars(statement)
        return [
            {
                "time": record.recognized_at.strftime("%Y-%m-%d %H:%M"),
                "subject_code": record.lecture.subject.subject_code,
                "lecture_number": record.lecture.lecture_number,
                "student_code": record.student.student_code,
                "student_name": record.student.full_name,
                "confidence": record.confidence,
            }
            for record in records
        ]

    def _face_profile_status(self) -> dict[str, int]:
        return {
            "pending": self._face_count("pending"),
            "approved": self._face_count("approved"),
            "rejected": self._face_count("rejected"),
            "students_without_approved_template": self._students_without_approved_template(),
        }

    def _students_without_approved_template(self) -> int:
        students = self.session.scalars(select(Student).where(Student.status == "active"))
        missing = 0
        for student in students:
            approved = self.session.scalar(
                select(FaceTemplate.id)
                .where(FaceTemplate.student_id == student.id, FaceTemplate.status == "approved")
                .limit(1)
            )
            if not approved:
                missing += 1
        return missing

    def _allowed_subject(self, actor: User, subject_id: int) -> Subject:
        subject = self.session.get(Subject, subject_id)
        if not subject:
            raise ValidationError("Subject was not found.")
        if actor.role == "admin":
            return subject
        if actor.role == "professor":
            if subject.professor_id != actor.id:
                raise AuthorizationError("You cannot access this subject.")
            return subject
        raise AuthorizationError("You cannot access this dashboard.")

    def _enrollment_count_for_subjects(self, subject_ids: list[int]) -> int:
        if not subject_ids:
            return 0
        return self._count(
            select(func.count(StudentSubject.id)).where(StudentSubject.subject_id.in_(subject_ids))
        )

    def _lecture_count_for_subjects(self, subject_ids: list[int]) -> int:
        if not subject_ids:
            return 0
        return self._count(select(func.count(Lecture.id)).where(Lecture.subject_id.in_(subject_ids)))

    def _face_count(self, status: str) -> int:
        return self._count(select(func.count(FaceTemplate.id)).where(FaceTemplate.status == status))

    def _count(self, statement) -> int:
        return int(self.session.scalar(statement) or 0)

    def _percentage(self, numerator: int, denominator: int) -> float:
        return (numerator / denominator * 100) if denominator else 0.0
