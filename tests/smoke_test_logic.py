from __future__ import annotations

import sys
from datetime import date, time
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.security import hash_password
from app.database.models import Base, FaceTemplate, User
from app.services.attendance_service import AttendanceService
from app.services.dashboard_service import DashboardService
from app.services.lecture_service import LectureService
from app.services.student_service import StudentService
from app.services.subject_service import SubjectService
from app.services.user_service import UserService


def main() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False, future=True)

    with Session() as session:
        admin = User(
            full_name="Admin",
            username="admin",
            password_hash=hash_password("admin123"),
            role="admin",
            is_active=True,
        )
        session.add(admin)
        session.flush()

        professor = UserService(session).create_professor(
            admin, "Dr Test", "professor1", "secret123"
        )
        subject = SubjectService(session).create_subject(admin, "CS12", "Computer Science", professor.id)
        present_student = StudentService(session).create_student(
            admin, "34", "Ahmed", "CS", "Level 1", "A"
        )
        absent_student = StudentService(session).create_student(
            admin, "35", "Mona", "CS", "Level 1", "A"
        )
        StudentService(session).assign_subjects(admin, present_student.id, [subject.id])
        StudentService(session).assign_subjects(admin, absent_student.id, [subject.id])

        approved_template = FaceTemplate(
            student_id=present_student.id,
            embedding=[0.1, 0.2, 0.3],
            model_name="test-model",
            embedding_dimension=3,
            status="approved",
            captured_by_user_id=admin.id,
            approved_by_user_id=admin.id,
        )
        session.add(approved_template)

        lecture = LectureService(session).create_lecture(
            professor,
            subject.id,
            6,
            "Lecture 6",
            date.today(),
            time(9, 0),
            "Room 1",
        )

        attendance = AttendanceService(session)
        first_record = attendance.mark_present(professor, lecture.id, present_student.id, 0.88)
        second_record = attendance.mark_present(professor, lecture.id, present_student.id, 0.99)
        report = attendance.lecture_report(professor, lecture.id)

        assert first_record.id == second_record.id, "Duplicate attendance row was created."
        assert report["present_count"] == 1, "Present count should be 1."
        assert report["absent_count"] == 1, "Absent count should be 1."
        assert report["absent_students"][0].student_code == "35", "Absent student calculation is wrong."
        assert len(attendance.approved_templates_for_lecture(professor, lecture.id)) == 1

        dashboard = DashboardService(session)
        admin_dashboard = dashboard.admin_dashboard(admin)
        assert admin_dashboard["kpis"]["professors"] == 1
        assert admin_dashboard["kpis"]["active_students"] == 2
        assert admin_dashboard["kpis"]["subjects"] == 1
        assert admin_dashboard["kpis"]["lectures"] == 1
        assert admin_dashboard["kpis"]["attendance_records"] == 1
        assert admin_dashboard["subject_summary"][0]["attendance_percentage"] == 50.0
        assert admin_dashboard["most_absent_students"][0]["student_code"] == "35"

        professor_dashboard = dashboard.professor_dashboard(professor)
        assert professor_dashboard["kpis"]["subjects"] == 1
        assert professor_dashboard["kpis"]["lectures"] == 1
        assert professor_dashboard["kpis"]["attendance_records"] == 1

        subject_dashboard = dashboard.subject_analytics(professor, subject.id)
        assert subject_dashboard["kpis"]["attendance_percentage"] == 50.0
        assert subject_dashboard["lecture_summary"][0]["absent"] == 1

    print("Smoke test passed: core attendance and dashboard logic works.")


if __name__ == "__main__":
    main()
