from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.database.connection import session_scope
from app.database.models import Lecture, User
from app.services.attendance_service import AttendanceService
from app.services.lecture_service import LectureService
from app.services.subject_service import SubjectService
from app.ui.attendance_report_window import AttendanceReportWindow
from app.ui.camera_attendance_window import CameraAttendanceWindow
from app.ui.lecture_form import LectureForm
from app.ui.qt_helpers import show_error


class ProfessorDashboard(QMainWindow):
    def __init__(self, actor: User) -> None:
        super().__init__()
        self.actor = actor
        self.child_windows: list[QWidget] = []
        self.setWindowTitle("Professor Dashboard")
        self.setMinimumSize(980, 620)

        self.subject_combo = QComboBox()
        self.subject_combo.currentIndexChanged.connect(self.refresh_lectures)
        self.lectures_table = QTableWidget(0, 6)
        self.lectures_table.setHorizontalHeaderLabels(
            ["ID", "Number", "Title", "Date", "Start time", "Location"]
        )
        self.summary_table = QTableWidget(0, 5)
        self.summary_table.setHorizontalHeaderLabels(
            ["Student code", "Student", "Present", "Lectures", "Attendance %"]
        )

        create = QPushButton("Create Lecture")
        start = QPushButton("Start Webcam Attendance")
        report = QPushButton("View Lecture Report")
        create.clicked.connect(self.create_lecture)
        start.clicked.connect(self.start_attendance)
        report.clicked.connect(self.view_report)

        buttons = QHBoxLayout()
        buttons.addWidget(create)
        buttons.addWidget(start)
        buttons.addWidget(report)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Assigned subject"))
        layout.addWidget(self.subject_combo)
        layout.addLayout(buttons)
        layout.addWidget(QLabel("Lectures"))
        layout.addWidget(self.lectures_table)
        layout.addWidget(QLabel("Subject Attendance Summary"))
        layout.addWidget(self.summary_table)
        self.setCentralWidget(page)
        self.refresh_subjects()

    def selected_subject_id(self) -> int | None:
        return self.subject_combo.currentData()

    def selected_lecture_id(self) -> int | None:
        row = self.lectures_table.currentRow()
        if row < 0 or not self.lectures_table.item(row, 0):
            return None
        return int(self.lectures_table.item(row, 0).text())

    def refresh_subjects(self) -> None:
        with session_scope() as session:
            subjects = SubjectService(session).list_professor_subjects(self.actor)
            self.subject_combo.clear()
            for subject in subjects:
                self.subject_combo.addItem(
                    f"{subject.subject_code} - {subject.subject_name}", subject.id
                )
        self.refresh_lectures()

    def refresh_lectures(self) -> None:
        subject_id = self.selected_subject_id()
        if not subject_id:
            self.lectures_table.setRowCount(0)
            self.summary_table.setRowCount(0)
            return
        with session_scope() as session:
            lectures = LectureService(session).list_lectures_for_subject(self.actor, subject_id)
            self.lectures_table.setRowCount(len(lectures))
            for row, lecture in enumerate(lectures):
                values = [
                    lecture.id,
                    lecture.lecture_number,
                    lecture.title,
                    lecture.lecture_date.isoformat(),
                    lecture.start_time.strftime("%H:%M"),
                    lecture.location or "",
                ]
                for col, value in enumerate(values):
                    self.lectures_table.setItem(row, col, QTableWidgetItem(str(value)))

            summary = AttendanceService(session).subject_summary(self.actor, subject_id)
            self.summary_table.setRowCount(len(summary))
            for row, item in enumerate(summary):
                student = item["student"]
                values = [
                    student.student_code,
                    student.full_name,
                    item["present_count"],
                    item["lecture_count"],
                    f"{item['percentage']:.1f}",
                ]
                for col, value in enumerate(values):
                    self.summary_table.setItem(row, col, QTableWidgetItem(str(value)))

    def create_lecture(self) -> None:
        subject_id = self.selected_subject_id()
        if not subject_id:
            return
        dialog = LectureForm(self)
        if dialog.exec():
            try:
                values = dialog.values()
                with session_scope() as session:
                    LectureService(session).create_lecture(
                        self.actor,
                        subject_id,
                        values["lecture_number"],
                        values["title"],
                        values["lecture_date"],
                        values["start_time"],
                        values["location"],
                    )
                self.refresh_lectures()
            except Exception as exc:
                show_error(self, str(exc))

    def start_attendance(self) -> None:
        lecture_id = self.selected_lecture_id()
        if not lecture_id:
            return
        with session_scope() as session:
            lecture = session.get(Lecture, lecture_id)
        if not lecture:
            return
        window = CameraAttendanceWindow(self.actor, lecture)
        self.child_windows.append(window)
        window.destroyed.connect(lambda *_: self.refresh_lectures())
        window.show()

    def view_report(self) -> None:
        lecture_id = self.selected_lecture_id()
        if not lecture_id:
            return
        with session_scope() as session:
            lecture = session.get(Lecture, lecture_id)
        if not lecture:
            return
        window = AttendanceReportWindow(self.actor, lecture)
        self.child_windows.append(window)
        window.show()
