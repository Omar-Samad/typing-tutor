# Typing Tutor

Typing Tutor is an English touch-typing course and practice tool for physical US QWERTY keyboards. The local Flask service stores each account's progress in SQLite. The JavaScript engine handles input, scoring, text generation and targeted practice in the browser.

**Status on 20 December 2026:** The backend and the separate core engine have passed integration tests together. The web interface is pending. Opening the root URL currently returns a JSON health response. The original Tkinter files in the repository record the desktop prototype. Use `run.py` for the web service.

## Run locally on Windows

Use 64-bit CPython 3.14 with pip. Run PowerShell in the project root. For development, install the declared dependency with internet access.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For the Windows review archive with a `wheels` folder, use the following installation instead. Its binary wheels target CPython 3.14 on Windows x64.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r requirements.txt
```

Initialize the database and start the local server.

```powershell
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe run.py
```

Open http://127.0.0.1:5000/ and look for `"status": "running"`. Stop with Ctrl+C. Initialization can be repeated safely on this schema. The local database and session signing key live under `instance/`. Keep them private. The application does not migrate legacy desktop accounts or synchronize computers.

## Verify the installation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests/backend -v
node --test --test-isolation=none "tests/core/*.test.mjs"
.\.venv\Scripts\python.exe -m unittest discover -s tests/integration -v
```

Node 24 is a test dependency only. The engine replay needs the integrated core modules and `data/words.json`. A backend-only checkout may skip that test and return 503 for the word list. Check the skipped count. The tests use synthetic data and independent databases.

## Team and documentation

| Member | Responsibility |
|---|---|
| Omar Samad | Backend, SQLite, API integration and coordination |
| Seerat Ahmad | UI and UX, instructional screens and frontend integration |
| Muhammad Kashif | Typing engine, scoring, practice generation and key guidance |

Read the [current requirements](docs/requirements.md), [original Assignment 1](docs/assignment-1.md), [API guide](docs/api.md) and [verification record](docs/verification.md). The team is responsible for reviewing all 120 lessons. AI assistance was used for backend development, testing and documentation. Individual contributions should be verified against the team's Git history.
