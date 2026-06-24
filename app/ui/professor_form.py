from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QDialog, QFormLayout, QLineEdit, QPushButton, QVBoxLayout


class ProfessorForm(QDialog):
    def __init__(self, parent=None, professor=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Professor")
        self.full_name = QLineEdit(getattr(professor, "full_name", ""))
        self.username = QLineEdit(getattr(professor, "username", ""))
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("Required for new professor")
        self.active = QCheckBox("Active")
        self.active.setChecked(getattr(professor, "is_active", True))

        save = QPushButton("Save")
        save.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Full name", self.full_name)
        form.addRow("Username", self.username)
        form.addRow("Password", self.password)
        form.addRow("", self.active)
        layout.addLayout(form)
        layout.addWidget(save)

    def values(self) -> dict[str, object]:
        return {
            "full_name": self.full_name.text(),
            "username": self.username.text(),
            "password": self.password.text(),
            "is_active": self.active.isChecked(),
        }
