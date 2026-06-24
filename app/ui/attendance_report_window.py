from __future__ import annotations

from PySide6.QtWidgets import QLabel, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget

from app.database.connection import session_scope
from app.database.models import Lecture, User
from app.services.attendance_service import AttendanceService


class AttendanceReportWindow(QWidget):
    def __init__(self, actor: User, lecture: Lecture) -> None:
        super().__init__()
        self.actor = actor
        self.lecture = lecture
        self.setWindowTitle(f"Attendance Report - Lecture {lecture.lecture_number}")
        self.setMinimumSize(760, 480)

        self.summary = QLabel()
        self.present_table = QTableWidget(0, 5)
        self.present_table.setHorizontalHeaderLabels(["Code", "Name", "Department", "Time", "Confidence"])
        self.absent_table = QTableWidget(0, 4)
        self.absent_table.setHorizontalHeaderLabels(["Code", "Name", "Department", "Group"])

        tabs = QTabWidget()
        tabs.addTab(self.present_table, "Present Students")
        tabs.addTab(self.absent_table, "Absent Students")

        layout = QVBoxLayout(self)
        layout.addWidget(self.summary)
        layout.addWidget(tabs)
        self.refresh()

    def refresh(self) -> None:
        with session_scope() as session:
            report = AttendanceService(session).lecture_report(self.actor, self.lecture.id)
            present_records = report["present_records"]
            absent_students = report["absent_students"]
            self.summary.setText(
                f"Enrolled: {report['enrolled_count']} | Present: {report['present_count']} | "
                f"Absent: {report['absent_count']}"
            )

            self.present_table.setRowCount(len(present_records))
            for row, record in enumerate(present_records):
                student = record.student
                values = [
                    student.student_code,
                    student.full_name,
                    student.department,
                    record.recognized_at.strftime("%H:%M:%S"),
                    f"{record.confidence:.2f}",
                ]
                for col, value in enumerate(values):
                    self.present_table.setItem(row, col, QTableWidgetItem(value))

            self.absent_table.setRowCount(len(absent_students))
            for row, student in enumerate(absent_students):
                values = [student.student_code, student.full_name, student.department, student.group_name]
                for col, value in enumerate(values):
                    self.absent_table.setItem(row, col, QTableWidgetItem(value))
