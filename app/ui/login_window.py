from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.database.connection import session_scope
from app.database.models import User
from app.services.auth_service import AuthService
from app.ui.qt_helpers import show_error, show_info


class LoginWindow(QWidget):
    logged_in = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Face Recognition Attendance System - Login")
        self.setMinimumWidth(360)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.login_button = QPushButton("Login")
        self.login_button.clicked.connect(self.login)

        layout = QVBoxLayout(self)
        title = QLabel("Face Recognition Attendance System")
        title.setStyleSheet("font-size: 18px; font-weight: 600;")
        layout.addWidget(title)
        layout.addWidget(QLabel("Username"))
        layout.addWidget(self.username_input)
        layout.addWidget(QLabel("Password"))
        layout.addWidget(self.password_input)
        layout.addWidget(self.login_button)

    def login(self) -> None:
        try:
            with session_scope() as session:
                user: User = AuthService(session).login(
                    self.username_input.text(),
                    self.password_input.text(),
                )
            if user.username == "admin":
                show_info(self, "Default admin account is active. Please change the password.")
            self.logged_in.emit(user)
        except Exception as exc:
            show_error(self, str(exc))
