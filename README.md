# EagleStart

A pre-arrival companion app for new university students, built from the Figma file
"EagleStart" (Flow 1 Student, Flow 2 Mentor, Flow 3 Admin).

- `frontend/` is the Kivy app (Python). It shows the Figma screens and calls the API.
- `backend/` is Django + Django REST Framework, with a SQLite database.

## Run it

You need Python 3.11+.

```powershell
pip install -r backend/requirements.txt -r frontend/requirements.txt
```

Start the API first (it migrates and loads the sample data on first run):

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
Reload the sample data any time with `python manage.py seed --reset` (in `backend/`).
Password-reset and support emails are printed in the backend terminal instead of being sent.
