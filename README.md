# Typing Tutor

Typing Tutor is an English touch-typing course and practice tool for physical US QWERTY keyboards. The local Flask service stores each account's progress in SQLite. The JavaScript engine handles input, scoring, text generation and targeted practice in the browser.

**Status on 20 December 2026** The integrated Flask site passed the Chrome journey with the expanded backend. Use `frontend.py` for the web interface or `run.py` for the API alone. Time and Words work with random words. Passage supports sentences, paragraphs and stories. Timed authored text remains preview-only pending engine support.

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

For a **fresh installation**, initialize the database and start the local server. If an existing database uses schema v1, follow the upgrade procedure below first.

```powershell
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe frontend.py
```

Open http://127.0.0.1:5000/ to register or sign in. Stop with Ctrl+C. Initialization can be repeated safely on this schema. The local database and session signing key live under `instance/`. Keep them private. The application does not migrate legacy desktop accounts or synchronize computers.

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


## Practice expansion and existing installations

The [practice contract](docs/practice-content.md) covers classified word pools, authored passages, category filters and the existing client format. The four UTF-8 collections are included in `data/practice/`. Restart Flask after updating them and run the release check.

~~~powershell
.\.venv\Scripts\python.exe -m flask --app app check-practice
~~~

Missing or incomplete collections fail the release check. The legacy `/api/v1/words` route still supports `data/words.json` when the new words file is absent. Never copy test samples into production.

### Upgrade SQLite v1 to v2

The API requires schema v2. Initialization refuses to overwrite v1. Stop all running servers and writers. Confirm that instance/typing_tutor.sqlite3 is the intended database. Keep a separate offline copy before upgrading. Only the database owner should run this command after approval.

~~~powershell
.\.venv\Scripts\python.exe -m flask --app app migrate-db
~~~

The command checks the old schema, saves a verified .bak beside the database and migrates inside a transaction. Keep backups private. Unknown schemas or failed checks halt the upgrade. A second successful invocation leaves v2 unchanged. Confirm history and saved lessons after restarting. If verification fails, stop writers and preserve the database and backup for investigation. Restore a verified backup in a separate location with the matching v1 application before considering any replacement. The older desktop typing_tutor.db is unrelated.
