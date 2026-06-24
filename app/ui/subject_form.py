from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QLineEdit, QPushButton, QVBoxLayout


class SubjectForm(QDialog):
    def __init__(self, parent=None, subject=None, professors=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Subject")
        self.subject_code = QLineEdit(getattr(subject, "subject_code", ""))
        self.subject_name = QLineEdit(getattr(subject, "subject_name", ""))
        self.professor = QComboBox()
        for item in professors or []:
            self.professor.addItem(f"{item.full_name} ({item.username})", item.id)
        if subject:
            index = self.professor.findData(subject.professor_id)
            if index >= 0:
                self.professor.setCurrentIndex(index)

        save = QPushButton("Save")
        save.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Subject code", self.subject_code)
        form.addRow("Subject name", self.subject_name)
        form.addRow("Professor", self.professor)
        layout.addLayout(form)
        layout.addWidget(save)

    def values(self) -> dict[str, object]:
        return {
            "subject_code": self.subject_code.text(),
            "subject_name": self.subject_name.text(),
            "professor_id": self.professor.currentData(),
        }
