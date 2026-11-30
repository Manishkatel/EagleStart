# EagleStart

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white) ![Kivy](https://img.shields.io/badge/Kivy-2.3-FFD046) ![Django](https://img.shields.io/badge/Django-4.2-092E20?logo=django&logoColor=white) ![DRF](https://img.shields.io/badge/Django%20REST%20Framework-3.17-A30000) ![SQLite](https://img.shields.io/badge/SQLite-database-003B57?logo=sqlite&logoColor=white)

A pre-arrival companion app for new university students, built from the Figma file
"EagleStart" (Flow 1 Student, Flow 2 Mentor, Flow 3 Admin).

- `frontend/` is the Kivy app (Python). It shows the Figma screens and calls the API.
- `backend/` is Django + Django REST Framework, with a SQLite database.

## 🎬 Demo video

[![EagleStart demo – click to watch the full 3-minute video](docs/demo-preview.gif)](demo/EagleStart_Demo.mp4)

**[▶ Watch the full 3-minute demo (MP4)](demo/EagleStart_Demo.mp4)** – Chakiya signs in as a student,
Maaz answers her as her mentor, and Manish runs the university as the admin.

## Screenshots

| Student home | Tasks | Ask a Mentor | Resources |
| --- | --- | --- | --- |
| <img src="docs/screenshots/s_home.png" width="200"> | <img src="docs/screenshots/s_tasks.png" width="200"> | <img src="docs/screenshots/s_question.png" width="200"> | <img src="docs/screenshots/library.png" width="200"> |
| **Mentor home** | **Students** | **Admin overview** | **Assign mentors** |
| <img src="docs/screenshots/m_home.png" width="200"> | <img src="docs/screenshots/m_students.png" width="200"> | <img src="docs/screenshots/a_home.png" width="200"> | <img src="docs/screenshots/a_assign.png" width="200"> |

## Team

| Name | Role |
| --- | --- |
| Manish Katel | Project Manager, Backend and Testing |
| Chakiya McKenzie | Frontend and Testing |
| Maaz Qayyum | Database Management and Frontend |
| Muhammad Sarim Naveed | Frontend Designer |

## Run it

You need Python 3.11+ (we use 3.13) on Windows. The project runs inside its own
virtual environment in `.venv/`, so nothing is installed into your global Python.

### 1. Set up the virtual environment (once)

```powershell
.\setup.ps1
```

This creates `.venv/` and installs the pinned packages from `backend/requirements.txt` and
`frontend/requirements.txt` into it. The run scripts below also do this automatically if `.venv/` is missing.

Prefer doing it by hand? Same thing:

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
pip install -r backend\requirements.txt -r frontend\requirements.txt
```

If PowerShell blocks the scripts, allow them for your user once with
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 2. Start the app

Both scripts use the Python in `.venv/`, so you don't need to activate it first.

Start the API (it migrates and loads the sample data on first run):

```powershell
.\run_backend.ps1
```

Then, in a second terminal, start the app:

```powershell
.\run_frontend.ps1
```

The app talks to `http://127.0.0.1:8000/api`. Set `EAGLESTART_API` to use another address
(for example `http://10.0.2.2:8000/api` from an Android emulator).

### Configuration

Everything has a working default for local development. `.env.example` lists the
environment variables you can set (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`,
`EAGLESTART_API`). Always set your own `DJANGO_SECRET_KEY` and `DJANGO_DEBUG=0` outside your machine.
The SQLite database is not committed; `run_backend.ps1` creates and seeds it.

## Sample accounts

All of these use the password `Eagle2026!`. Pick the matching role on the sign-in screen.

| Role | Name | Email |
| --- | --- | --- |
| Student | Chakiya McKenzie | mckenzie.chakiya@usm.edu |
| Mentor | Maaz Qayyum | qayyum.maaz@usm.edu |
| Admin | Manish Katel | katel.manish@usm.edu |
| Student (no mentor yet) | Muhammad Sarim Naveed | naveed.muhammad@usm.edu |

The admin account can also use the Django admin at http://127.0.0.1:8000/django-admin/.
Reload the sample data any time with `..\.venv\Scripts\python.exe manage.py seed --reset` (in `backend/`).
Password-reset and support emails are printed in the backend terminal instead of being sent.

## What each role can do

**Student:** dashboard with progress, next tasks and latest mentor reply; task tracker with
search, All / To do / Done filters and sort by due date or name; task details with status and
checklist; new / edit / delete task; Ask a Mentor inbox, new question, reply in a thread;
Resource Center with topic filters, search, saved guides; profile, change password, help.

**Mentor:** dashboard (students, questions, on-track counts); student list with On track /
Check in filters and search; student detail with tasks still to do; message a student;
questions list with Pending / Answered filters; reply to a question.

**Admin:** overview (students, mentors, overall progress); manage tasks (create, edit, delete;
new tasks are copied to every student); manage resources (publish a guide); assign mentors to
students without one; people list with search, Students / Mentors filters; send a password
reset, deactivate or reactivate an account.

## Data model (`backend/core/models.py`)

- `University`
- `User`: email login, `role` (student / mentor / admin), `university`, `mentor` (for students), saved guides
- `TaskTemplate` + `TemplateChecklistItem`: tasks an admin assigns to all students
- `StudentTask` + `ChecklistItem`: each student's own copy, with status and ticked items
- `Question` + `QuestionMessage`: a student's question to their mentor and the replies
- `DirectMessage`: mentor to student message
- `Resource`: campus guide (topic, sections or free text)
- `SupportRequest`: "Contact support" messages

## API

Token auth: `POST /api/auth/login` returns a token; send it as `Authorization: Token <key>`.

| Area | Endpoints |
| --- | --- |
| Auth | `auth/login`, `auth/signup`, `auth/password-reset`, `auth/logout`, `auth/change-password`, `me`, `help` |
| Student | `student/dashboard`, `tasks`, `tasks/<id>` |
| Questions | `questions`, `questions/<id>`, `questions/<id>/reply` |
| Resources | `resources`, `resources/<id>`, `resources/<id>/save` |
| Mentor | `mentor/dashboard`, `mentor/students`, `mentor/students/<id>`, `mentor/students/<id>/message` |
| Admin | `admin/overview`, `admin/people`, `admin/people/<id>`, `.../reset-password`, `.../deactivate`, `admin/unassigned`, `admin/mentors`, `admin/assign`, `admin/tasks`, `admin/tasks/<id>` |

## Checks

```powershell
cd backend; ..\.venv\Scripts\python.exe manage.py test core
```

With the backend running, `.\.venv\Scripts\python.exe frontend\tools\smoke.py` opens every screen for all three
roles and saves a screenshot of each to `frontend/smoke_out/`.

## Design notes

- Colors, sizes, radii and icons come from the Figma file. Icons were exported as SVG
  (`frontend/assets/*.svg`) and rendered to PNG for Kivy (`python frontend/tools/svg2png.py`).
- The design uses the Inter font. Drop `Inter-Regular.ttf`, `Inter-Medium.ttf`,
  `Inter-SemiBold.ttf` and `Inter-Bold.ttf` into `frontend/assets/fonts/` to use it; until then
  the app uses Segoe UI on Windows (Roboto elsewhere).
- The iPhone status bar and home indicator drawn in the mockups are left out, since they belong
  to the phone, not the app.
- Counts such as "12 students" or "73 accounts" are computed from the real data, so they show
  the sample database's numbers rather than the mockup's.
