from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.database.connection import initialize_database
from app.database.models import User
from app.ui.admin_dashboard import AdminDashboard
from app.ui.login_window import LoginWindow
from app.ui.professor_dashboard import ProfessorDashboard


class AttendanceApplication:
    def __init__(self) -> None:
        self.qt_app = QApplication(sys.argv)
        self.login_window = LoginWindow()
        self.current_window = None
        self.login_window.logged_in.connect(self.open_dashboard)

    def run(self) -> int:
        initialize_database()
        self.login_window.show()
        return self.qt_app.exec()

    def open_dashboard(self, user: User) -> None:
        self.login_window.hide()
        if user.role == "admin":
            self.current_window = AdminDashboard(user)
        else:
            self.current_window = ProfessorDashboard(user)
        self.current_window.show()


if __name__ == "__main__":
    raise SystemExit(AttendanceApplication().run())
