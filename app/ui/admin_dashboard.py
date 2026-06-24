from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.database.connection import session_scope
from app.database.models import Student, Subject, User
from app.services.attendance_service import AttendanceService
from app.services.face_approval_service import FaceApprovalService
from app.services.student_service import StudentService
from app.services.subject_service import SubjectService
from app.services.user_service import UserService
from app.ui.camera_registration_window import CameraRegistrationWindow
from app.ui.professor_form import ProfessorForm
from app.ui.qt_helpers import show_error, show_info
from app.ui.student_form import StudentForm
from app.ui.subject_form import SubjectForm


class AdminDashboard(QMainWindow):
    def __init__(self, actor: User) -> None:
        super().__init__()
        self.actor = actor
        self.child_windows: list[QWidget] = []
        self.setWindowTitle("Admin Dashboard")
        self.setMinimumSize(1040, 680)

        tabs = QTabWidget()
        tabs.addTab(self._professors_tab(), "Professors")
        tabs.addTab(self._subjects_tab(), "Subjects")
        tabs.addTab(self._students_tab(), "Students")
        tabs.addTab(self._enrollment_tab(), "Enrollments")
        tabs.addTab(self._face_approval_tab(), "Face Approval")
        tabs.addTab(self._reports_tab(), "Attendance Records")
        self.setCentralWidget(tabs)

        self.refresh_all()

    def _professors_tab(self) -> QWidget:
        page = QWidget()
        self.professors_table = QTableWidget(0, 4)
        self.professors_table.setHorizontalHeaderLabels(["ID", "Full name", "Username", "Active"])
        add = QPushButton("Add Professor")
        edit = QPushButton("Edit Selected")
        add.clicked.connect(self.add_professor)
        edit.clicked.connect(self.edit_professor)
        buttons = QHBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(edit)
        layout = QVBoxLayout(page)
        layout.addLayout(buttons)
        layout.addWidget(self.professors_table)
        return page

    def _subjects_tab(self) -> QWidget:
        page = QWidget()
        self.subjects_table = QTableWidget(0, 4)
        self.subjects_table.setHorizontalHeaderLabels(["ID", "Code", "Name", "Professor"])
        add = QPushButton("Add Subject")
        edit = QPushButton("Edit Selected")
        add.clicked.connect(self.add_subject)
        edit.clicked.connect(self.edit_subject)
        buttons = QHBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(edit)
        layout = QVBoxLayout(page)
        layout.addLayout(buttons)
        layout.addWidget(self.subjects_table)
        return page

    def _students_tab(self) -> QWidget:
        page = QWidget()
        self.students_table = QTableWidget(0, 7)
        self.students_table.setHorizontalHeaderLabels(
            ["ID", "Code", "Name", "Department", "Level", "Group", "Status"]
        )
        add = QPushButton("Add Student")
        edit = QPushButton("Edit Selected")
        capture = QPushButton("Capture Face")
        add.clicked.connect(self.add_student)
        edit.clicked.connect(self.edit_student)
        capture.clicked.connect(self.capture_face)
        buttons = QHBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(edit)
        buttons.addWidget(capture)
        layout = QVBoxLayout(page)
        layout.addLayout(buttons)
        layout.addWidget(self.students_table)
        return page

    def _enrollment_tab(self) -> QWidget:
        page = QWidget()
        self.enroll_student_combo = QComboBox()
        self.enroll_subjects = QListWidget()
        self.enroll_subjects.setSelectionMode(QListWidget.NoSelection)
        save = QPushButton("Save Student Subject Assignments")
        self.enroll_student_combo.currentIndexChanged.connect(self.refresh_enrollment_checks)
        save.clicked.connect(self.save_enrollments)
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Student"))
        layout.addWidget(self.enroll_student_combo)
        layout.addWidget(QLabel("Subjects"))
        layout.addWidget(self.enroll_subjects)
        layout.addWidget(save)
        return page

    def _face_approval_tab(self) -> QWidget:
        page = QWidget()
        self.pending_faces_table = QTableWidget(0, 6)
        self.pending_faces_table.setHorizontalHeaderLabels(
            ["ID", "Student", "Code", "Model", "Dimension", "Captured at"]
        )
        approve = QPushButton("Approve Selected")
        reject = QPushButton("Reject Selected")
        approve.clicked.connect(self.approve_face)
        reject.clicked.connect(self.reject_face)
        buttons = QHBoxLayout()
        buttons.addWidget(approve)
        buttons.addWidget(reject)
        layout = QVBoxLayout(page)
        layout.addLayout(buttons)
        layout.addWidget(self.pending_faces_table)
        return page

    def _reports_tab(self) -> QWidget:
        page = QWidget()
        self.admin_records_table = QTableWidget(0, 7)
        self.admin_records_table.setHorizontalHeaderLabels(
            ["Lecture", "Subject", "Student code", "Student", "Status", "Time", "Confidence"]
        )
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh_reports)
        layout = QVBoxLayout(page)
        layout.addWidget(refresh)
        layout.addWidget(self.admin_records_table)
        return page

    def refresh_all(self) -> None:
        self.refresh_professors()
        self.refresh_subjects()
        self.refresh_students()
        self.refresh_enrollment_lists()
        self.refresh_pending_faces()
        self.refresh_reports()

    def selected_id(self, table: QTableWidget) -> int | None:
        row = table.currentRow()
        if row < 0 or not table.item(row, 0):
            return None
        return int(table.item(row, 0).text())

    def refresh_professors(self) -> None:
        with session_scope() as session:
            professors = UserService(session).list_professors(self.actor)
            self.professors_table.setRowCount(len(professors))
            for row, professor in enumerate(professors):
                values = [professor.id, professor.full_name, professor.username, "Yes" if professor.is_active else "No"]
                for col, value in enumerate(values):
                    self.professors_table.setItem(row, col, QTableWidgetItem(str(value)))

    def add_professor(self) -> None:
        dialog = ProfessorForm(self)
        if dialog.exec():
            try:
                values = dialog.values()
                with session_scope() as session:
                    UserService(session).create_professor(
                        self.actor,
                        values["full_name"],
                        values["username"],
                        values["password"],
                    )
                self.refresh_all()
            except Exception as exc:
                show_error(self, str(exc))

    def edit_professor(self) -> None:
        professor_id = self.selected_id(self.professors_table)
        if not professor_id:
            return
        with session_scope() as session:
            professor = session.get(User, professor_id)
        dialog = ProfessorForm(self, professor)
        if dialog.exec():
            try:
                values = dialog.values()
                with session_scope() as session:
                    UserService(session).update_professor(
                        self.actor,
                        professor_id,
                        values["full_name"],
                        values["username"],
                        values["is_active"],
                        values["password"] or None,
                    )
            except Exception as exc:
                show_error(self, str(exc))
                return
        self.refresh_all()

    def refresh_subjects(self) -> None:
        with session_scope() as session:
            subjects = SubjectService(session).list_all_subjects(self.actor)
            self.subjects_table.setRowCount(len(subjects))
            for row, subject in enumerate(subjects):
                values = [
                    subject.id,
                    subject.subject_code,
                    subject.subject_name,
                    subject.professor.full_name,
                ]
                for col, value in enumerate(values):
                    self.subjects_table.setItem(row, col, QTableWidgetItem(str(value)))

    def add_subject(self) -> None:
        with session_scope() as session:
            professors = UserService(session).list_professors(self.actor)
        dialog = SubjectForm(self, professors=professors)
        if dialog.exec():
            try:
                values = dialog.values()
                with session_scope() as session:
                    SubjectService(session).create_subject(
                        self.actor,
                        values["subject_code"],
                        values["subject_name"],
                        values["professor_id"],
                    )
            except Exception as exc:
                show_error(self, str(exc))
                return
        self.refresh_all()

    def edit_subject(self) -> None:
        subject_id = self.selected_id(self.subjects_table)
        if not subject_id:
            return
        with session_scope() as session:
            professors = UserService(session).list_professors(self.actor)
            subject = session.get(Subject, subject_id)
        dialog = SubjectForm(self, subject=subject, professors=professors)
        if dialog.exec():
            try:
                values = dialog.values()
                with session_scope() as session:
                    SubjectService(session).update_subject(
                        self.actor,
                        subject_id,
                        values["subject_code"],
                        values["subject_name"],
                        values["professor_id"],
                    )
            except Exception as exc:
                show_error(self, str(exc))
                return
        self.refresh_all()

    def refresh_students(self) -> None:
        with session_scope() as session:
            students = StudentService(session).list_students(self.actor)
            self.students_table.setRowCount(len(students))
            for row, student in enumerate(students):
                values = [
                    student.id,
                    student.student_code,
                    student.full_name,
                    student.department,
                    student.academic_level,
                    student.group_name,
                    student.status,
                ]
                for col, value in enumerate(values):
                    self.students_table.setItem(row, col, QTableWidgetItem(str(value)))

    def add_student(self) -> None:
        dialog = StudentForm(self)
        if dialog.exec():
            try:
                values = dialog.values()
                with session_scope() as session:
                    StudentService(session).create_student(
                        self.actor,
                        values["student_code"],
                        values["full_name"],
                        values["department"],
                        values["academic_level"],
                        values["group_name"],
                    )
                self.refresh_all()
            except Exception as exc:
                show_error(self, str(exc))

    def edit_student(self) -> None:
        student_id = self.selected_id(self.students_table)
        if not student_id:
            return
        with session_scope() as session:
            student = session.get(Student, student_id)
        dialog = StudentForm(self, student)
        if dialog.exec():
            try:
                values = dialog.values()
                with session_scope() as session:
                    StudentService(session).update_student(
                        self.actor,
                        student_id,
                        values["student_code"],
                        values["full_name"],
                        values["department"],
                        values["academic_level"],
                        values["group_name"],
                        values["status"],
                    )
            except Exception as exc:
                show_error(self, str(exc))
                return
        self.refresh_all()

    def capture_face(self) -> None:
        student_id = self.selected_id(self.students_table)
        if not student_id:
            show_error(self, "Select a student first, then click Capture Face.")
            return
        with session_scope() as session:
            student = session.get(Student, student_id)
        if not student:
            show_error(self, "Selected student was not found.")
            return
        window = CameraRegistrationWindow(self.actor, student)
        window.template_saved.connect(self.refresh_pending_faces)
        self.child_windows.append(window)
        window.show()

    def refresh_enrollment_lists(self) -> None:
        with session_scope() as session:
            students = StudentService(session).list_students(self.actor)
            subjects = SubjectService(session).list_all_subjects(self.actor)
            self.enroll_student_combo.blockSignals(True)
            self.enroll_student_combo.clear()
            for student in students:
                self.enroll_student_combo.addItem(f"{student.full_name} ({student.student_code})", student.id)
            self.enroll_student_combo.blockSignals(False)
            self.enroll_subjects.clear()
            for subject in subjects:
                item = QListWidgetItem(f"{subject.subject_code} - {subject.subject_name}")
                item.setData(Qt.UserRole, subject.id)
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Unchecked)
                self.enroll_subjects.addItem(item)
        self.refresh_enrollment_checks()

    def refresh_enrollment_checks(self) -> None:
        student_id = self.enroll_student_combo.currentData()
        if not student_id:
            return
        with session_scope() as session:
            student = session.get(Student, student_id)
            assigned = {enrollment.subject_id for enrollment in student.enrollments} if student else set()
        for index in range(self.enroll_subjects.count()):
            item = self.enroll_subjects.item(index)
            item.setCheckState(Qt.Checked if item.data(Qt.UserRole) in assigned else Qt.Unchecked)

    def save_enrollments(self) -> None:
        student_id = self.enroll_student_combo.currentData()
        subject_ids = [
            self.enroll_subjects.item(index).data(Qt.UserRole)
            for index in range(self.enroll_subjects.count())
            if self.enroll_subjects.item(index).checkState() == Qt.Checked
        ]
        try:
            with session_scope() as session:
                StudentService(session).assign_subjects(self.actor, student_id, subject_ids)
            show_info(self, "Student subject assignments saved.")
        except Exception as exc:
            show_error(self, str(exc))

    def refresh_pending_faces(self) -> None:
        with session_scope() as session:
            templates = FaceApprovalService(session).list_pending(self.actor)
            self.pending_faces_table.setRowCount(len(templates))
            for row, template in enumerate(templates):
                student = template.student
                values = [
                    template.id,
                    student.full_name,
                    student.student_code,
                    template.model_name,
                    template.embedding_dimension,
                    template.created_at.strftime("%Y-%m-%d %H:%M"),
                ]
                for col, value in enumerate(values):
                    self.pending_faces_table.setItem(row, col, QTableWidgetItem(str(value)))

    def approve_face(self) -> None:
        self._set_face_status("approve")

    def reject_face(self) -> None:
        self._set_face_status("reject")

    def _set_face_status(self, action: str) -> None:
        template_id = self.selected_id(self.pending_faces_table)
        if not template_id:
            return
        try:
            with session_scope() as session:
                service = FaceApprovalService(session)
                if action == "approve":
                    service.approve(self.actor, template_id)
                else:
                    service.reject(self.actor, template_id)
            self.refresh_pending_faces()
        except Exception as exc:
            show_error(self, str(exc))

    def refresh_reports(self) -> None:
        with session_scope() as session:
            records = AttendanceService(session).admin_basic_report(self.actor)
            self.admin_records_table.setRowCount(len(records))
            for row, record in enumerate(records):
                lecture = record.lecture
                student = record.student
                values = [
                    lecture.lecture_number,
                    lecture.subject.subject_code,
                    student.student_code,
                    student.full_name,
                    record.status,
                    record.recognized_at.strftime("%Y-%m-%d %H:%M"),
                    f"{record.confidence:.2f}",
                ]
                for col, value in enumerate(values):
                    self.admin_records_table.setItem(row, col, QTableWidgetItem(str(value)))
