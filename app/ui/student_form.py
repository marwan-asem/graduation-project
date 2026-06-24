from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QLineEdit, QPushButton, QVBoxLayout


class StudentForm(QDialog):
    def __init__(self, parent=None, student=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Student")
        self.student_code = QLineEdit(getattr(student, "student_code", ""))
        self.full_name = QLineEdit(getattr(student, "full_name", ""))
        self.department = QLineEdit(getattr(student, "department", ""))
        self.academic_level = QLineEdit(getattr(student, "academic_level", ""))
        self.group_name = QLineEdit(getattr(student, "group_name", ""))
        self.status = QComboBox()
        self.status.addItems(["active", "inactive"])
        if student:
            self.status.setCurrentText(student.status)

        save = QPushButton("Save")
        save.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Student code", self.student_code)
        form.addRow("Full name", self.full_name)
        form.addRow("Department", self.department)
        form.addRow("Academic level", self.academic_level)
        form.addRow("Group", self.group_name)
        form.addRow("Status", self.status)
        layout.addLayout(form)
        layout.addWidget(save)

    def values(self) -> dict[str, object]:
        return {
            "student_code": self.student_code.text(),
            "full_name": self.full_name.text(),
            "department": self.department.text(),
            "academic_level": self.academic_level.text(),
            "group_name": self.group_name.text(),
            "status": self.status.currentText(),
        }
