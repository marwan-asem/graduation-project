from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.core.permissions import require_admin
from app.database.models import Student, StudentSubject, Subject, User
from app.database.repositories import Repository


class StudentService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = Repository(session)

    def create_student(
        self,
        actor: User,
        student_code: str,
        full_name: str,
        department: str,
        academic_level: str,
        group_name: str,
    ) -> Student:
        require_admin(actor)
        if self.session.scalar(select(Student).where(Student.student_code == student_code.strip())):
            raise ValidationError("Student code already exists.")

        student = Student(
            student_code=student_code.strip(),
            full_name=full_name.strip(),
            department=department.strip(),
            academic_level=academic_level.strip(),
            group_name=group_name.strip(),
            status="active",
        )
        self.session.add(student)
        self.session.flush()
        return student

    def update_student(
        self,
        actor: User,
        student_id: int,
        student_code: str,
        full_name: str,
        department: str,
        academic_level: str,
        group_name: str,
        status: str,
    ) -> Student:
        require_admin(actor)
        student = self.session.get(Student, student_id)
        if not student:
            raise ValidationError("Student was not found.")
        existing = self.session.scalar(
            select(Student).where(Student.student_code == student_code.strip(), Student.id != student_id)
        )
        if existing:
            raise ValidationError("Student code already exists.")
        if status not in {"active", "inactive"}:
            raise ValidationError("Invalid student status.")

        student.student_code = student_code.strip()
        student.full_name = full_name.strip()
        student.department = department.strip()
        student.academic_level = academic_level.strip()
        student.group_name = group_name.strip()
        student.status = status
        self.session.flush()
        return student

    def assign_subjects(self, actor: User, student_id: int, subject_ids: list[int]) -> None:
        require_admin(actor)
        student = self.session.get(Student, student_id)
        if not student:
            raise ValidationError("Student was not found.")

        valid_subject_ids = set(
            self.session.scalars(select(Subject.id).where(Subject.id.in_(subject_ids))).all()
        )
        if valid_subject_ids != set(subject_ids):
            raise ValidationError("One or more subjects were not found.")

        self.session.query(StudentSubject).filter(StudentSubject.student_id == student_id).delete()
        for subject_id in subject_ids:
            self.session.add(StudentSubject(student_id=student_id, subject_id=subject_id))
        self.session.flush()

    def list_students(self, actor: User) -> list[Student]:
        require_admin(actor)
        return self.repo.list_students()
