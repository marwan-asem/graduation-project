# Face Recognition Attendance System

Offline Python desktop app for student attendance using face recognition, PySide6, OpenCV, SQLAlchemy, Alembic, and PostgreSQL 15.

## Stage 1 Features

- Admin login.
- Default admin seed on first run:
  - Username: `admin`
  - Password: `admin123`
- Professor account management.
- Subject management with one assigned professor per subject.
- Student management.
- Student-to-subject enrollment.
- Webcam-based face sample capture.
- Face embeddings stored as pending templates.
- Admin approval or rejection of face templates.
- Professor login.
- Professors see only assigned subjects.
- Manual lecture creation.
- Webcam attendance session for a selected lecture.
- Duplicate attendance prevention with `lecture_id + student_id`.
- Lecture report with present and absent students.
- Subject attendance percentage summary.
- Local web dashboard connected to the same PostgreSQL database.
- Admin and professor dashboard views with KPIs, subject summaries, lecture drill-downs, risk lists, and face-profile status.

## Important Privacy Rule

The application stores face embeddings only. It does not store raw face images.

The current first-stage embedding backend is `opencv-local-grayscale-v1`, an offline OpenCV baseline. It is intentionally isolated in `app/face/embedder.py` so a stronger production model can replace it later without changing UI, database, or attendance business rules.

## Requirements

- Python 3.11+
- PostgreSQL 15
- A working laptop webcam

## Setup

1. Create a PostgreSQL database and user:

```sql
CREATE DATABASE attendance_app;
CREATE USER attendance_user WITH PASSWORD 'attendance_password';
GRANT ALL PRIVILEGES ON DATABASE attendance_app TO attendance_user;
```

2. Create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Copy environment settings:

```powershell
Copy-Item .env.example .env
```

5. Edit `.env` if your PostgreSQL username, password, host, or database name is different.

6. Run migrations:

```powershell
alembic upgrade head
```

7. Start the app:

```powershell
python main.py
```

8. Start the web dashboard in a second PowerShell window:

```powershell
python run_dashboard.py
```

Then open:

```text
http://127.0.0.1:8000
```

Use the same Admin or Professor accounts from the desktop app.

## Add Demo Data Without UI

For dashboard testing, you can insert fake data directly into the database:

```powershell
python tools\seed_demo_data.py
```

This creates demo professors, subjects, students, enrollments, lectures, face-template statuses, and attendance records. Demo data uses clear prefixes such as `demo.professor1`, `DEMO-CS101`, and `DEMO-001`.

Demo professor login:

```text
Username: demo.professor1
Password: demo123
```

The app also calls `create_all()` on startup as a first-run convenience, but Alembic migrations are the recommended schema path.

## Suggested First Test

1. Login as `admin` / `admin123`.
2. Create a professor.
3. Create subject `CS12` and assign it to the professor.
4. Create student Ahmed.
5. Assign Ahmed to `CS12`.
6. Capture 3 to 5 face samples for Ahmed.
7. Approve Ahmed's pending face template.
8. Login as the professor.
9. Create Lecture 6 for `CS12`.
10. Start webcam attendance.
11. Confirm Ahmed appears once in the lecture report.

## Attendance Rule

Only present students are stored in `attendance_records`.

Absent students are calculated as:

```text
students enrolled in the subject - students present in the lecture
```

No absence rows are inserted.
