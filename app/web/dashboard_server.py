from __future__ import annotations

import html
import json
import secrets
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from app.database.connection import initialize_database, session_scope
from app.database.models import User
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService


SESSIONS: dict[str, int] = {}
COOKIE_NAME = "attendance_dashboard_session"


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    initialize_database()
    server = ThreadingHTTPServer((host, port), DashboardRequestHandler)
    print(f"Dashboard running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


class DashboardRequestHandler(BaseHTTPRequestHandler):
    server_version = "AttendanceDashboard/1.0"

    def do_GET(self) -> None:
        try:
            self._handle_get()
        except StopRequest:
            return
        except Exception as exc:
            self._html_response(
                page("Server Error", error_box(str(exc)), None),
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )

    def do_POST(self) -> None:
        try:
            if self.path == "/login":
                self._login()
            else:
                self._redirect("/login")
        except StopRequest:
            return
        except Exception as exc:
            if self.path == "/login":
                self._html_response(login_page(str(exc)), status=HTTPStatus.UNAUTHORIZED)
            else:
                self._html_response(
                    page("Server Error", error_box(str(exc)), None),
                    status=HTTPStatus.INTERNAL_SERVER_ERROR,
                )

    def _handle_get(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path in {"/", ""}:
            user = self._current_user()
            if not user:
                self._redirect("/login")
            elif user.role == "admin":
                self._redirect("/admin/dashboard")
            else:
                self._redirect("/professor/dashboard")
            return
        if path == "/login":
            self._html_response(login_page())
            return
        if path == "/logout":
            self._logout()
            return
        if path == "/api/admin/kpis":
            self._api_admin_kpis()
            return
        if path == "/api/professor/kpis":
            self._api_professor_kpis()
            return

        user = self._require_user()
        if path == "/admin/dashboard":
            self._admin_dashboard(user)
        elif path == "/admin/subjects":
            self._admin_subjects(user)
        elif path == "/admin/students":
            self._admin_students(user)
        elif path == "/admin/face-profiles":
            self._admin_face_profiles(user)
        elif path == "/admin/attendance":
            self._admin_attendance(user)
        elif path == "/professor/dashboard":
            self._professor_dashboard(user)
        elif path == "/professor/subjects":
            self._professor_subject(user, query)
        elif path == "/professor/lectures":
            self._professor_lecture(user, query)
        else:
            self._html_response(page("Not Found", error_box("Page was not found."), user), HTTPStatus.NOT_FOUND)

    def _login(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        form_data = self.rfile.read(length).decode("utf-8")
        fields = parse_qs(form_data)
        username = fields.get("username", [""])[0]
        password = fields.get("password", [""])[0]
        with session_scope() as session:
            user = AuthService(session).login(username, password)
            token = secrets.token_urlsafe(32)
            SESSIONS[token] = user.id
        target = "/admin/dashboard" if user.role == "admin" else "/professor/dashboard"
        headers = [("Set-Cookie", f"{COOKIE_NAME}={token}; HttpOnly; SameSite=Lax; Path=/")]
        self._redirect(target, extra_headers=headers)

    def _logout(self) -> None:
        token = self._session_token()
        if token:
            SESSIONS.pop(token, None)
        self._redirect("/login", extra_headers=[("Set-Cookie", f"{COOKIE_NAME}=; Max-Age=0; Path=/")])

    def _admin_dashboard(self, user: User) -> None:
        self._require_role(user, "admin")
        with session_scope() as session:
            data = DashboardService(session).admin_dashboard(user)
        kpis = data["kpis"]
        body = heading("Admin Dashboard", "System-wide live analytics from PostgreSQL")
        body += kpi_grid(
            [
                ("Professors", kpis["professors"], "Professor accounts"),
                ("Active Students", kpis["active_students"], "Currently active"),
                ("Subjects", kpis["subjects"], "Created subjects"),
                ("Lectures", kpis["lectures"], "Created lectures"),
                ("Attendance Rows", kpis["attendance_records"], "Present records"),
                ("Overall %", f"{kpis['overall_attendance_percentage']:.1f}%", "Across all subjects"),
                ("Pending Faces", kpis["pending_faces"], "Need approval"),
                ("Approved Faces", kpis["approved_faces"], "Ready for recognition"),
            ]
        )
        body += section_title("Subject Attendance Summary")
        body += subject_summary_table(data["subject_summary"], admin=True)
        body += section_title("Recent Attendance")
        body += recent_attendance_table(data["recent_attendance"])
        self._html_response(page("Admin Dashboard", body, user))

    def _admin_subjects(self, user: User) -> None:
        self._require_role(user, "admin")
        with session_scope() as session:
            data = DashboardService(session).admin_dashboard(user)
        body = heading("Subjects", "Attendance summary for all subjects")
        body += subject_summary_table(data["subject_summary"], admin=True, include_bars=True)
        self._html_response(page("Subjects", body, user))

    def _admin_students(self, user: User) -> None:
        self._require_role(user, "admin")
        with session_scope() as session:
            data = DashboardService(session).admin_dashboard(user)
        body = heading("Most Absent Students", "Risk list calculated from enrollment and attendance")
        body += student_risk_table(data["most_absent_students"])
        self._html_response(page("Students", body, user))

    def _admin_face_profiles(self, user: User) -> None:
        self._require_role(user, "admin")
        with session_scope() as session:
            data = DashboardService(session).admin_dashboard(user)
        status = data["face_profile_status"]
        body = heading("Face Profiles", "Template approval status")
        body += kpi_grid(
            [
                ("Pending", status["pending"], "Waiting for admin review"),
                ("Approved", status["approved"], "Can be recognized"),
                ("Rejected", status["rejected"], "Not used"),
                ("Missing Approved", status["students_without_approved_template"], "Active students without approved template"),
            ]
        )
        self._html_response(page("Face Profiles", body, user))

    def _admin_attendance(self, user: User) -> None:
        self._require_role(user, "admin")
        with session_scope() as session:
            data = DashboardService(session).admin_dashboard(user)
        body = heading("Recent Attendance", "Latest present records saved by webcam attendance")
        body += recent_attendance_table(data["recent_attendance"])
        self._html_response(page("Recent Attendance", body, user))

    def _professor_dashboard(self, user: User) -> None:
        self._require_role(user, "professor")
        with session_scope() as session:
            data = DashboardService(session).professor_dashboard(user)
        kpis = data["kpis"]
        body = heading("Professor Dashboard", "Analytics for your assigned subjects only")
        body += kpi_grid(
            [
                ("Subjects", kpis["subjects"], "Assigned subjects"),
                ("Enrolled Students", kpis["enrolled_students"], "Across your subjects"),
                ("Lectures", kpis["lectures"], "Created lectures"),
                ("Present Rows", kpis["attendance_records"], "Saved attendance rows"),
                ("Overall %", f"{kpis['overall_attendance_percentage']:.1f}%", "Your subjects"),
                ("Low Attendance", kpis["low_attendance_students"], "Students under 60%"),
            ]
        )
        body += section_title("My Subjects")
        body += subject_summary_table(data["subject_summary"], admin=False, include_bars=True)
        body += section_title("Low Attendance Students")
        body += student_risk_table(data["low_attendance_students"])
        self._html_response(page("Professor Dashboard", body, user))

    def _professor_subject(self, user: User, query: dict[str, list[str]]) -> None:
        self._require_role(user, "professor")
        subject_id = int(query.get("subject_id", ["0"])[0])
        with session_scope() as session:
            data = DashboardService(session).subject_analytics(user, subject_id)
        subject = data["subject"]
        kpis = data["kpis"]
        body = heading(
            f"{subject['code']} - {subject['name']}",
            "Subject analytics, lecture trends, and student percentages",
        )
        body += kpi_grid(
            [
                ("Students", kpis["students"], "Enrolled"),
                ("Lectures", kpis["lectures"], "Created"),
                ("Present Rows", kpis["present_records"], "Saved records"),
                ("Attendance %", f"{kpis['attendance_percentage']:.1f}%", "Subject overall"),
            ]
        )
        body += section_title("Lecture Trend")
        body += lecture_summary_table(data["lecture_summary"])
        body += section_title("Student Attendance")
        body += student_risk_table(data["student_summary"])
        self._html_response(page("Subject Analytics", body, user))

    def _professor_lecture(self, user: User, query: dict[str, list[str]]) -> None:
        self._require_role(user, "professor")
        lecture_id = int(query.get("lecture_id", ["0"])[0])
        with session_scope() as session:
            data = DashboardService(session).lecture_report(user, lecture_id)
        lecture = data["lecture"]
        body = heading(
            f"Lecture {lecture['number']} - {lecture['title']}",
            f"{lecture['subject_code']} | {lecture['date']} {lecture['start_time']}",
        )
        body += kpi_grid(
            [
                ("Enrolled", data["enrolled_count"], "Students"),
                ("Present", data["present_count"], "Recorded rows"),
                ("Absent", data["absent_count"], "Calculated"),
                ("Attendance %", f"{data['attendance_percentage']:.1f}%", "Lecture result"),
            ]
        )
        body += section_title("Present Students")
        body += present_table(data["present"])
        body += section_title("Absent Students")
        body += absent_table(data["absent"])
        self._html_response(page("Lecture Report", body, user))

    def _api_admin_kpis(self) -> None:
        user = self._require_user()
        self._require_role(user, "admin")
        with session_scope() as session:
            data = DashboardService(session).admin_dashboard(user)
        self._json_response(data["kpis"])

    def _api_professor_kpis(self) -> None:
        user = self._require_user()
        self._require_role(user, "professor")
        with session_scope() as session:
            data = DashboardService(session).professor_dashboard(user)
        self._json_response(data["kpis"])

    def _current_user(self) -> User | None:
        token = self._session_token()
        if not token or token not in SESSIONS:
            return None
        with session_scope() as session:
            return session.get(User, SESSIONS[token])

    def _require_user(self) -> User:
        user = self._current_user()
        if not user:
            self._redirect("/login")
            raise StopRequest
        return user

    def _require_role(self, user: User, role: str) -> None:
        if user.role != role:
            self._html_response(page("Forbidden", error_box("You cannot access this page."), user), HTTPStatus.FORBIDDEN)
            raise StopRequest

    def _session_token(self) -> str | None:
        cookie_header = self.headers.get("Cookie")
        if not cookie_header:
            return None
        cookie = SimpleCookie(cookie_header)
        value = cookie.get(COOKIE_NAME)
        return value.value if value else None

    def _html_response(self, content: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _json_response(self, data: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(data, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _redirect(self, target: str, extra_headers: list[tuple[str, str]] | None = None) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", target)
        for key, value in extra_headers or []:
            self.send_header(key, value)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.address_string()} - {format % args}")


class StopRequest(Exception):
    pass


def esc(value: object) -> str:
    return html.escape(str(value))


def page(title: str, body: str, user: User | None) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)} | Attendance Dashboard</title>
  <style>{CSS}</style>
</head>
<body>
  {sidebar(user)}
  <main class="main">
    {topbar(user)}
    {body}
  </main>
</body>
</html>"""


def login_page(error: str = "") -> str:
    message = f"<div class='error'>{esc(error)}</div>" if error else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Login | Attendance Dashboard</title>
  <style>{CSS}</style>
</head>
<body class="login-body">
  <form class="login-card" method="post" action="/login">
    <h1>Attendance Dashboard</h1>
    <p>Login using the same Admin or Professor account from the desktop app.</p>
    {message}
    <label>Username</label>
    <input name="username" autocomplete="username" required>
    <label>Password</label>
    <input name="password" type="password" autocomplete="current-password" required>
    <button type="submit">Login</button>
  </form>
</body>
</html>"""


def sidebar(user: User | None) -> str:
    if not user:
        return ""
    if user.role == "admin":
        links = [
            ("/admin/dashboard", "Dashboard"),
            ("/admin/subjects", "Subjects"),
            ("/admin/students", "Students"),
            ("/admin/face-profiles", "Face Profiles"),
            ("/admin/attendance", "Attendance"),
        ]
    else:
        links = [
            ("/professor/dashboard", "Dashboard"),
        ]
    items = "".join(f"<a href='{href}'>{esc(label)}</a>" for href, label in links)
    return f"<aside class='sidebar'><h2>Attendance</h2><p>{esc(user.role.title())}</p><nav>{items}</nav></aside>"


def topbar(user: User | None) -> str:
    if not user:
        return ""
    return f"<header class='topbar'><span>{esc(user.full_name)}</span><a href='/logout'>Logout</a></header>"


def heading(title: str, subtitle: str) -> str:
    return f"<section class='hero'><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></section>"


def section_title(title: str) -> str:
    return f"<h2 class='section-title'>{esc(title)}</h2>"


def error_box(message: str) -> str:
    return f"<div class='error'>{esc(message)}</div>"


def kpi_grid(items: list[tuple[str, object, str]]) -> str:
    cards = "".join(
        f"<article class='kpi'><span>{esc(title)}</span><strong>{esc(value)}</strong><small>{esc(subtitle)}</small></article>"
        for title, value, subtitle in items
    )
    return f"<section class='kpi-grid'>{cards}</section>"


def subject_summary_table(rows: list[dict[str, object]], admin: bool, include_bars: bool = False) -> str:
    headers = ["Code", "Subject"]
    if admin:
        headers.append("Professor")
    headers += ["Students", "Lectures", "Present Rows", "Attendance %"]
    if not rows:
        return empty_state("No subjects found.")
    body = ""
    for row in rows:
        pct = float(row["attendance_percentage"])
        link = f"/professor/subjects?subject_id={row['subject_id']}"
        pct_html = progress_cell(pct) if include_bars else f"{pct:.1f}%"
        cells = [
            linked(row["subject_code"], link) if not admin else row["subject_code"],
            row["subject_name"],
        ]
        if admin:
            cells.append(row["professor"])
        cells += [row["students"], row["lectures"], row["present_records"], pct_html]
        body += table_row(cells, raw_first=not admin, raw_last=include_bars)
    return table(headers, body)


def student_risk_table(rows: list[dict[str, object]]) -> str:
    if not rows:
        return empty_state("No student risk data yet.")
    body = ""
    for row in rows:
        body += table_row(
            [
                row["student_code"],
                row["student_name"],
                row["department"],
                row["expected"],
                row["present"],
                row["absent"],
                progress_cell(float(row["attendance_percentage"])),
            ],
            raw_last=True,
        )
    return table(["Code", "Student", "Department", "Expected", "Present", "Absent", "Attendance %"], body)


def lecture_summary_table(rows: list[dict[str, object]]) -> str:
    if not rows:
        return empty_state("No lectures created yet.")
    body = ""
    for row in rows:
        body += table_row(
            [
                linked(row["lecture_number"], f"/professor/lectures?lecture_id={row['lecture_id']}"),
                row["title"],
                row["date"],
                row["present"],
                row["absent"],
                progress_cell(float(row["attendance_percentage"])),
            ],
            raw_first=True,
            raw_last=True,
        )
    return table(["Lecture", "Title", "Date", "Present", "Absent", "Attendance %"], body)


def recent_attendance_table(rows: list[dict[str, object]]) -> str:
    if not rows:
        return empty_state("No attendance records yet.")
    body = "".join(
        table_row(
            [
                row["time"],
                row["subject_code"],
                row["lecture_number"],
                row["student_code"],
                row["student_name"],
                f"{float(row['confidence']):.2f}",
            ]
        )
        for row in rows
    )
    return table(["Time", "Subject", "Lecture", "Student Code", "Student", "Confidence"], body)


def present_table(rows: list[dict[str, object]]) -> str:
    if not rows:
        return empty_state("No present students recorded.")
    body = "".join(
        table_row([row["student_code"], row["student_name"], row["department"], row["time"], f"{float(row['confidence']):.2f}"])
        for row in rows
    )
    return table(["Code", "Student", "Department", "Recognized At", "Confidence"], body)


def absent_table(rows: list[dict[str, object]]) -> str:
    if not rows:
        return empty_state("No absent students.")
    body = "".join(
        table_row([row["student_code"], row["student_name"], row["department"], row["group"]])
        for row in rows
    )
    return table(["Code", "Student", "Department", "Group"], body)


def table(headers: list[str], body: str) -> str:
    head = "".join(f"<th>{esc(header)}</th>" for header in headers)
    return f"<div class='table-wrap'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def table_row(cells: list[object], raw_first: bool = False, raw_last: bool = False) -> str:
    rendered = []
    last_index = len(cells) - 1
    for index, cell in enumerate(cells):
        if (index == 0 and raw_first) or (index == last_index and raw_last):
            rendered.append(f"<td>{cell}</td>")
        else:
            rendered.append(f"<td>{esc(cell)}</td>")
    return "<tr>" + "".join(rendered) + "</tr>"


def linked(value: object, href: str) -> str:
    return f"<a class='table-link' href='{esc(href)}'>{esc(value)}</a>"


def progress_cell(value: float) -> str:
    value = max(0.0, min(100.0, value))
    return f"<div class='progress'><div style='width:{value:.1f}%'></div><span>{value:.1f}%</span></div>"


def empty_state(message: str) -> str:
    return f"<div class='empty'>{esc(message)}</div>"


CSS = """
:root {
  --navy: #0f172a;
  --blue: #2563eb;
  --cyan: #06b6d4;
  --green: #16a34a;
  --slate: #475569;
  --muted: #64748b;
  --line: #d8e1ec;
  --bg: #f6f8fb;
  --panel: #ffffff;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--navy);
  font-family: "Segoe UI", Arial, sans-serif;
}
.sidebar {
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  width: 240px;
  background: #0b2545;
  color: white;
  padding: 24px 18px;
}
.sidebar h2 { margin: 0 0 4px; font-size: 22px; }
.sidebar p { margin: 0 0 28px; color: #bae6fd; }
.sidebar a {
  display: block;
  color: #e0f2fe;
  text-decoration: none;
  padding: 11px 12px;
  border-radius: 8px;
  margin-bottom: 6px;
}
.sidebar a:hover { background: rgba(255,255,255,.12); }
.main { margin-left: 240px; padding: 24px 32px 60px; }
.topbar {
  display: flex;
  justify-content: flex-end;
  gap: 18px;
  align-items: center;
  margin-bottom: 18px;
  color: var(--slate);
}
.topbar a { color: var(--blue); text-decoration: none; font-weight: 600; }
.hero {
  background: linear-gradient(135deg, #ffffff, #eff6ff);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 24px;
  margin-bottom: 20px;
}
.hero h1 { margin: 0 0 6px; font-size: 30px; }
.hero p { margin: 0; color: var(--slate); }
.section-title { margin: 28px 0 12px; font-size: 20px; }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(160px, 1fr));
  gap: 14px;
}
.kpi {
  background: var(--panel);
  border: 1px solid var(--line);
  border-left: 5px solid var(--cyan);
  border-radius: 8px;
  padding: 16px;
}
.kpi span { display: block; color: var(--slate); font-size: 13px; font-weight: 700; }
.kpi strong { display: block; margin: 8px 0 4px; font-size: 28px; }
.kpi small { color: var(--muted); }
.table-wrap {
  overflow-x: auto;
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
}
table { width: 100%; border-collapse: collapse; }
th, td {
  padding: 12px 14px;
  border-bottom: 1px solid var(--line);
  text-align: left;
  font-size: 14px;
}
th { background: #eff6ff; color: #0b2545; font-size: 13px; }
tr:last-child td { border-bottom: none; }
.table-link { color: var(--blue); font-weight: 700; text-decoration: none; }
.progress {
  position: relative;
  height: 24px;
  background: #e2e8f0;
  border-radius: 999px;
  overflow: hidden;
  min-width: 140px;
}
.progress div {
  position: absolute;
  inset: 0 auto 0 0;
  background: linear-gradient(90deg, var(--green), var(--cyan));
}
.progress span {
  position: relative;
  display: block;
  text-align: center;
  font-size: 12px;
  line-height: 24px;
  font-weight: 700;
}
.empty, .error {
  padding: 16px;
  border-radius: 8px;
  background: #fff7ed;
  border: 1px solid #fed7aa;
  color: #9a3412;
}
.login-body {
  min-height: 100vh;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #0b2545, #0f766e);
}
.login-card {
  width: 380px;
  background: white;
  border-radius: 8px;
  padding: 28px;
  box-shadow: 0 16px 60px rgba(0,0,0,.25);
}
.login-card h1 { margin: 0 0 8px; }
.login-card p { color: var(--slate); margin-bottom: 20px; }
.login-card label { display: block; margin: 12px 0 6px; font-weight: 700; }
.login-card input {
  width: 100%;
  padding: 11px 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
}
.login-card button {
  width: 100%;
  margin-top: 18px;
  padding: 12px;
  border: 0;
  border-radius: 8px;
  background: var(--blue);
  color: white;
  font-weight: 700;
  cursor: pointer;
}
@media (max-width: 900px) {
  .sidebar { position: static; width: auto; }
  .main { margin-left: 0; padding: 18px; }
  .kpi-grid { grid-template-columns: repeat(2, minmax(140px, 1fr)); }
}
"""
