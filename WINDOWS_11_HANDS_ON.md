# Windows 11 Hands-On Setup Guide

This guide takes you from a fresh Windows 11 machine to running the Face Recognition Attendance System.

## 1. Install Required Software

### Install Python

1. Download Python 3.11 or newer from:

   https://www.python.org/downloads/windows/

2. Run the installer.
3. Enable this checkbox before installing:

```text
Add python.exe to PATH
```

4. Verify Python from PowerShell:

```powershell
python --version
pip --version
```

### Install PostgreSQL 15

1. Download PostgreSQL 15 from:

   https://www.postgresql.org/download/windows/

2. Run the installer.
3. Remember the password you set for the PostgreSQL `postgres` user.
4. Keep the default port:

```text
5432
```

5. After installation, open PowerShell and verify:

```powershell
psql --version
```

If `psql` is not recognized, open **SQL Shell (psql)** from the Start menu instead.

## 2. Open The Project Folder

Open PowerShell and go to the project:

```powershell
cd "C:\Users\marwa\OneDrive\Documents\New project 2\attendance_app"
```

## 3. Create PostgreSQL Database

Open SQL Shell:

```powershell
psql -U postgres
```

Enter the PostgreSQL password you created during installation.

Then run:

```sql
CREATE DATABASE attendance_app;
CREATE USER attendance_user WITH PASSWORD 'attendance_password';
GRANT ALL PRIVILEGES ON DATABASE attendance_app TO attendance_user;
\c attendance_app
GRANT ALL ON SCHEMA public TO attendance_user;
\q
```

## 4. Create Python Virtual Environment

From the project folder:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

You should now see `(.venv)` at the start of your PowerShell line.

## 5. Install Python Dependencies

Run:

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

This installs:

- PySide6
- SQLAlchemy
- Alembic
- PostgreSQL driver
- bcrypt
- OpenCV
- NumPy
- python-dotenv

## 6. Create Environment File

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` in Notepad:

```powershell
notepad .env
```

Default content:

```env
DATABASE_URL=postgresql+psycopg://attendance_user:attendance_password@localhost:5432/attendance_app
APP_ENV=development
FACE_MATCH_THRESHOLD=0.45
CAMERA_INDEX=0
```

If you used the same database username and password from this guide, you do not need to change anything.

## 7. Run Database Migrations

Run:

```powershell
alembic upgrade head
```

This creates the database tables:

- users
- students
- subjects
- student_subjects
- lectures
- face_templates
- attendance_records

## 8. Start The Application

Run:

```powershell
python main.py
```

The login window should open.

## 9. First Login

Use the default admin account:

```text
Username: admin
Password: admin123
```

After login, the app will show a warning recommending that you change the default password.

## 10. First End-To-End Test

### Admin Setup

1. Login as `admin`.
2. Open the **Professors** tab.
3. Click **Add Professor**.
4. Create a professor account.
5. Open the **Subjects** tab.
6. Click **Add Subject**.
7. Create a subject, for example:

```text
Subject code: CS12
Subject name: Computer Science
Professor: the professor you created
```

8. Open the **Students** tab.
9. Click **Add Student**.
10. Create a student, for example:

```text
Student code: 34
Full name: Ahmed
Department: CS
Academic level: Level 1
Group: A
```

11. Open the **Enrollments** tab.
12. Select Ahmed.
13. Check subject `CS12`.
14. Click **Save Student Subject Assignments**.

### Face Registration

1. Open the **Students** tab.
2. Select Ahmed.
3. Click **Capture Face**.
4. Make sure one face is visible in the webcam.
5. Capture 3 to 5 samples.
6. Click **Save Pending Template**.
7. Open the **Face Approval** tab.
8. Select Ahmed's pending template.
9. Click **Approve Selected**.

### Professor Attendance

1. Close the app.
2. Run it again:

```powershell
python main.py
```

3. Login using the professor account.
4. Select subject `CS12`.
5. Click **Create Lecture**.
6. Create Lecture 6:

```text
Lecture number: 6
Title: Lecture 6
Date: today
Start time: current time
Location: optional
```

7. Select Lecture 6 in the table.
8. Click **Start Webcam Attendance**.
9. Put Ahmed in front of the webcam.
10. When recognized, the app stores one attendance record.
11. If Ahmed appears again, no duplicate row is stored.
12. Click **Stop Attendance**.
13. Click **View Lecture Report**.

The report should show:

- Ahmed as present if recognized.
- Ahmed as absent if no attendance row exists.

## 11. Important Rules

The app stores only present attendance records.

It does not store absent records.

Absent students are calculated like this:

```text
students enrolled in selected subject - students present in selected lecture
```

The app stores face embeddings only.

It does not store raw face images.

## 12. Run The Web Dashboard

The web dashboard is a browser view connected to the same PostgreSQL database as the desktop app.

Open a second PowerShell window and run:

```powershell
cd "C:\Users\marwa\OneDrive\Documents\New project 2\attendance_app"
.\.venv\Scripts\Activate.ps1
python run_dashboard.py
```

When you see this message:

```text
Dashboard running at http://127.0.0.1:8000
```

Open your browser and go to:

```text
http://127.0.0.1:8000
```

Login using the same accounts from the desktop application:

- Admin can see system-wide professors, students, subjects, lectures, attendance, and face-template status.
- Professor can see only assigned subjects, lecture reports, student attendance percentages, and low-attendance students.

The dashboard does not create another database. It reads from the existing `DATABASE_URL` in `.env`.

## 13. Add Fake Data Without The UI

For testing the dashboard, you can insert demo data directly into PostgreSQL.

Run:

```powershell
cd "C:\Users\marwa\OneDrive\Documents\New project 2\attendance_app"
.\.venv\Scripts\Activate.ps1
python tools\seed_demo_data.py
```

The script creates:

- 2 demo professors
- 3 demo subjects
- 30 demo students
- Student-subject enrollments
- 18 demo lectures
- Approved, pending, and rejected face templates
- Attendance records with different attendance percentages

The demo records use names and codes like:

```text
demo.professor1
DEMO-CS101
DEMO-001
```

Demo professor login:

```text
Username: demo.professor1
Password: demo123
```

After running the script, refresh the browser dashboard at:

```text
http://127.0.0.1:8000
```

## 14. Common Problems

### `psql` is not recognized

Use **SQL Shell (psql)** from the Windows Start menu, or add PostgreSQL `bin` folder to PATH.

Typical path:

```text
C:\Program Files\PostgreSQL\15\bin
```

### PowerShell blocks `.venv` activation

Run:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### `alembic upgrade head` cannot connect to database

Check:

- PostgreSQL service is running.
- Database name is `attendance_app`.
- Username is `attendance_user`.
- Password is `attendance_password`.
- `.env` has the correct `DATABASE_URL`.

### Webcam does not open

Check:

- Windows camera privacy settings allow desktop apps to use the camera.
- No other app is already using the webcam.
- Try changing `CAMERA_INDEX` in `.env`:

```env
CAMERA_INDEX=1
```

Then run the app again.

### Recognition is weak

The first-stage implementation uses an offline OpenCV baseline embedder. Use clear lighting, one face at a time, and capture several good samples. The embedder is isolated in `app/face/embedder.py` so it can be upgraded later to a stronger face-recognition model.

## 15. Daily Run Commands

To run the desktop app:

```powershell
cd "C:\Users\marwa\OneDrive\Documents\New project 2\attendance_app"
.\.venv\Scripts\Activate.ps1
python main.py
```

To run the web dashboard:

```powershell
cd "C:\Users\marwa\OneDrive\Documents\New project 2\attendance_app"
.\.venv\Scripts\Activate.ps1
python run_dashboard.py
```
