# Project Hierarchy

## Face Recognition Attendance System

This file shows the project structure without the `docs` folder.

```text
attendance_app/
├── main.py
├── run_dashboard.py
├── requirements.txt
├── README.md
├── WINDOWS_11_HANDS_ON.md
├── PROJECT_HIERARCHY.md
├── alembic.ini
├── app/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── exceptions.py
│   │   ├── permissions.py
│   │   └── security.py
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── models.py
│   │   ├── repositories.py
│   │   └── migrations/
│   │       ├── env.py
│   │       ├── script.py.mako
│   │       └── versions/
│   │           └── 0001_initial_schema.py
│   ├── face/
│   │   ├── __init__.py
│   │   ├── camera.py
│   │   ├── detector.py
│   │   ├── embedder.py
│   │   ├── quality_check.py
│   │   └── recognizer.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── attendance_service.py
│   │   ├── auth_service.py
│   │   ├── dashboard_service.py
│   │   ├── face_approval_service.py
│   │   ├── face_template_service.py
│   │   ├── lecture_service.py
│   │   ├── student_service.py
│   │   ├── subject_service.py
│   │   └── user_service.py
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── admin_dashboard.py
│   │   ├── attendance_report_window.py
│   │   ├── camera_attendance_window.py
│   │   ├── camera_registration_window.py
│   │   ├── lecture_form.py
│   │   ├── login_window.py
│   │   ├── professor_dashboard.py
│   │   ├── professor_form.py
│   │   ├── qt_helpers.py
│   │   ├── student_form.py
│   │   └── subject_form.py
│   └── web/
│       ├── __init__.py
│       └── dashboard_server.py
├── tests/
│   └── smoke_test_logic.py
└── tools/
    ├── build_graduation_book.py
    ├── build_graduation_presentation.mjs
    └── seed_demo_data.py
```

## High-Level Architecture

```text
main.py
└── Desktop Application Startup
    └── app/ui/
        ├── Login Window
        ├── Admin Dashboard
        ├── Professor Dashboard
        ├── Student Forms
        ├── Subject Forms
        ├── Camera Registration
        └── Camera Attendance

run_dashboard.py
└── Web Dashboard Startup
    └── app/web/dashboard_server.py
        ├── Login Page
        ├── Admin Dashboard Pages
        ├── Professor Dashboard Pages
        └── Dashboard API Endpoints

app/services/
└── Business Logic Layer
    ├── Authentication
    ├── User Management
    ├── Student Management
    ├── Subject Management
    ├── Lecture Management
    ├── Face Template Management
    ├── Face Approval
    ├── Attendance
    └── Dashboard Analytics

app/database/
└── Data Access Layer
    ├── SQLAlchemy Models
    ├── Database Connection
    ├── Repositories
    └── Alembic Migrations

app/face/
└── Face Recognition Layer
    ├── Camera Access
    ├── Face Detection
    ├── Face Embedding
    ├── Quality Checks
    └── Face Matching
```

## Folder Responsibilities

| Path | Responsibility |
|---|---|
| `main.py` | Starts the PySide6 desktop application. |
| `run_dashboard.py` | Starts the local web dashboard at `http://127.0.0.1:8000`. |
| `app/core/` | Shared configuration, password security, permissions, and custom exceptions. |
| `app/database/` | PostgreSQL connection, SQLAlchemy models, repository queries, and migrations. |
| `app/face/` | Webcam handling, face detection, face embedding, quality checks, and recognition. |
| `app/services/` | Main business logic used by both UI and dashboard. |
| `app/ui/` | Desktop application screens and forms. |
| `app/web/` | Browser dashboard server, routes, pages, and API responses. |
| `tests/` | Smoke tests for core attendance and dashboard logic. |
| `tools/` | Helper scripts for demo data and generated graduation materials. |

## Application Flow

```text
User
├── Desktop App
│   ├── Login
│   ├── Manage Professors
│   ├── Manage Subjects
│   ├── Manage Students
│   ├── Capture Face Templates
│   ├── Approve Face Templates
│   ├── Create Lectures
│   └── Capture Attendance
│
└── Web Dashboard
    ├── Login
    ├── View KPIs
    ├── View Subject Analytics
    ├── View Lecture Reports
    ├── View Low-Attendance Students
    └── View Face-Template Status

Both applications use:
└── app/services/
    └── app/database/
        └── PostgreSQL Database
```

## Layered Design

```text
Presentation Layer
├── app/ui/
└── app/web/

Business Logic Layer
└── app/services/

Face Recognition Layer
└── app/face/

Data Layer
└── app/database/

Configuration and Security Layer
└── app/core/
```

## Important Entry Points

| File | Purpose |
|---|---|
| `main.py` | Run the desktop app. |
| `run_dashboard.py` | Run the web dashboard. |
| `tools/seed_demo_data.py` | Insert fake demo data into the database for testing. |
| `tests/smoke_test_logic.py` | Test core attendance and dashboard logic. |
| `app/database/migrations/versions/0001_initial_schema.py` | Initial database schema migration. |
