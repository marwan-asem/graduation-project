from __future__ import annotations

from PySide6.QtCore import QDate, QTime
from PySide6.QtWidgets import QDateEdit, QDialog, QFormLayout, QLineEdit, QPushButton, QSpinBox, QTimeEdit, QVBoxLayout


class LectureForm(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Lecture")
        self.lecture_number = QSpinBox()
        self.lecture_number.setRange(1, 999)
        self.title = QLineEdit()
        self.lecture_date = QDateEdit(QDate.currentDate())
        self.lecture_date.setCalendarPopup(True)
        self.start_time = QTimeEdit(QTime.currentTime())
        self.location = QLineEdit()

        save = QPushButton("Create")
        save.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Lecture number", self.lecture_number)
        form.addRow("Title", self.title)
        form.addRow("Date", self.lecture_date)
        form.addRow("Start time", self.start_time)
        form.addRow("Location", self.location)
        layout.addLayout(form)
        layout.addWidget(save)

    def values(self) -> dict[str, object]:
        return {
            "lecture_number": self.lecture_number.value(),
            "title": self.title.text(),
            "lecture_date": self.lecture_date.date().toPython(),
            "start_time": self.start_time.time().toPython(),
            "location": self.location.text(),
        }
