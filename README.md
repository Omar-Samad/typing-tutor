# Typing Tutor

Learn English touch typing on a physical US QWERTY keyboard. Typing Tutor runs a local web server and saves each learner's progress on the same computer. After setup you can use the application without internet access.

## Quick start on Windows

1. Install **standard CPython 3.14 for Windows x64** with pip and the Python launcher from [python.org](https://www.python.org/downloads/windows/). Choose the regular 64-bit build. The bundled packages target this build specifically. Python itself is a prerequisite.
2. **Extract all** of the submission ZIP to a writable folder. In the extracted folder, find README.md and the two batch files. Running them inside the ZIP will fail.
3. Double-click **setup.bat**. Wait for "Setup complete" and press a key. Setup creates a private .venv environment, installs dependencies, checks all four collections and the curriculum, and prepares the database. It can be run again without resetting existing accounts.
4. Double-click **start.bat**. Keep the console open. Your browser should open [Typing Tutor](http://127.0.0.1:5000/) automatically. If needed, open the address printed in the console.
5. Select **Create account**, register and sign in. Choose **Lessons** to learn finger placement or **Practice** to take a test.
6. Press **Ctrl+C** in the server window to stop it. Confirm if Windows asks. Closing a browser tab alone leaves the server running. Next time, run only **start.bat**.

The university ZIP includes seven Python wheels in the wheels folder for offline Windows installation. Keep them together. The setup script uses pip with --no-index when wheels are present. GitHub downloads omit the wheels and use an internet connection for the first installation. Neither option needs manual environment activation.

## Get the source from GitHub

Open [Omar-Samad/typing-tutor](https://github.com/Omar-Samad/typing-tutor), choose **Code > Download ZIP** and extract the archive. Alternatively, install Git and run the following commands.

~~~text
git clone https://github.com/Omar-Samad/typing-tutor.git
cd typing-tutor
~~~

On Windows, follow the quick start above. Keep the folder in a location where your account can create files. No administrator rights or separate database service are needed for normal use.

## What you can do

- Create an account with a unique username and email. Sign in with either identifier. Password visibility controls and confirmation feedback help catch mistakes.
- Learn posture, home position and finger assignments. Work through 120 lessons covering letters, capitals, numbers, punctuation, symbols, sentences and paragraphs. A lesson passes at 90% accuracy. A saved pass stays complete even after a failed retry.
- See correct characters in white, mistakes in red and the caret in amber. After a lesson, an optional exercise can target up to three keys with at least five attempts and accuracy below 90%.
- Choose **Time** (5 to 3,600 seconds) or **Words** (1 to 1,000 words). Select easy, medium or hard content. The library contains 5,000 words, 1,000 sentences, 300 paragraphs and 150 stories. Random words support optional numbers and punctuation.
- Start typing to begin timing. Use Backspace to correct mistakes. In practice, pressing Space early skips the rest of the word and counts the missed letters. Restart repeats a test and Next Test selects new content when available.
- Review speed, accuracy and elapsed time at the end. WPM uses five final correct characters per standard word. Accuracy uses all character attempts, including corrected mistakes.
- Check completed lesson count and personal bests under **Progress**. The **Leaderboard** displays up to 20 learners per configuration, one best qualifying score per account. Both reports require at least 90% practice accuracy for scores.

## Requirements and architecture

- Windows x64 with standard CPython 3.14, pip, venv and SQLite 3.37 or newer. Development used Python 3.14.3. Use a recent browser with JavaScript and cookies enabled, such as Chrome or Edge.
- Flask 3.1.3 serves the HTML pages and JSON API. Jinja templates, CSS, SVG and vanilla JavaScript run the interface. The browser handles keystrokes, timing and scoring. Python validates results and stores them in SQLite.
- The Windows ZIP includes Flask, Werkzeug, Jinja2, MarkupSafe, Click, ItsDangerous and Blinker. Online pip resolves dependencies from requirements.txt. Node.js and Playwright are only needed for testing.
- The server listens on 127.0.0.1. Use it for local learning. Accounts and scores are separate across installations.

| Location | Purpose |
|---|---|
| run.py | Main launcher, database initialization, optional browser and API-only mode |
| frontend.py | HTML routes and page access |
| app/ | Application factory, authentication, validation, database schema, migrations, content and reports |
| templates/ and static/ | Pages, styles, diagrams, interface modules and typing engine |
| data/ | Lesson curriculum, practice collections and compatible word list |
| tests/ | Backend, engine, integration and browser tests with synthetic fixtures |
| instance/ | Private local data created on first use |

## Manual installation

Use these commands from the extracted project root as an alternative to the batch files. Manual startup does not require the setup marker used by start.bat.

### Windows PowerShell

~~~powershell
py -3.14 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
if (Test-Path ".\wheels\*.whl") {
    & $py -m pip install --no-index --find-links .\wheels -r requirements.txt
} else {
    & $py -m pip install -r requirements.txt
}
& $py -m pip check
& $py -m flask --app app check-practice
& $py run.py --open-browser
~~~

### Linux and macOS

These manual steps are unverified on Linux and macOS. Install Python 3.14 with venv and pip through your operating system or Python distributor. Use an online package installation for your platform. The Windows wheels and batch files are platform-specific.

~~~sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m flask --app app check-practice
.venv/bin/python run.py
~~~

Open http://127.0.0.1:5000/ in a browser. The default run.py command initializes a fresh database and serves the full website. For JSON API work only, use run.py --api-only. Add --port 5050 to the Python command to select a different available port.

## Local data and troubleshooting

Each installation creates instance/typing_tutor.sqlite3 and a private instance/session.key. The database holds account details, password hashes, attempts and per-key counts. Flask uses the key to sign session cookies. Keep the entire instance folder private. Stop the server before backing up that folder. Keep backups outside the repository and exclude them from submissions.

| Problem | What to do |
|---|---|
| Python missing or incompatible | Install regular Windows x64 Python 3.14 with pip and the launcher. Reopen the terminal and run setup.bat again. |
| Setup fails when installing packages | Extract the entire ZIP again into a new folder if the bundled wheels are incomplete. For GitHub downloads check internet access. |
| Folder moved or virtual environment broken | Stop the app, rename .venv and run setup.bat again. Keep instance intact. |
| Port 5000 already in use | Check the existing site or stop its server with Ctrl+C. To run a second copy in PowerShell, set $env:TYPING_TUTOR_PORT = '5050' and run .\start.bat in that session. |
| Browser did not open | Keep the server running and visit the exact URL printed in its console. |
| Lessons or practice missing | Verify data/lessons.json and the four files under data/practice/. Restore the original files and repeat setup. |
| Database version or schema error | Stop all copies, verify the folder and back up instance. Follow the upgrade instructions below for a recognized older database. Do not overwrite an unknown database. |

### Existing installations

The current SQLite schema is version 3. Normal setup initializes an empty database or checks an existing one. It does not automatically migrate an older schema. Only the database owner should upgrade a recognized version 1 or 2 installation. Stop all writers and make a separate verified backup first. From the project root on Windows run the following command, then repeat setup and verify your saved progress.

~~~powershell
.\.venv\Scripts\python.exe -m flask --app app migrate-db
~~~

The migration also creates a verified .bak copy before upgrading. If validation fails, preserve the original files and backups for investigation.

## Automated tests

After setup, install Node.js 24 for the JavaScript engine and integration replay. From the project root run these PowerShell commands. Check for skips if Node is unavailable. Tests use temporary databases and synthetic accounts.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py -B -m unittest discover -s tests/backend
node --test --test-isolation=none "tests/core/*.test.mjs"
node tests/core/check-curriculum.mjs
& $py -B -m unittest discover -s tests/integration
& $py -B -m flask --app app check-practice
~~~

For the browser journey, install Chrome or Edge. This optional development step needs npm and internet access to install Playwright Core outside the project. The runner starts its own temporary Flask server. Set BROWSER to msedge to repeat with Edge.

~~~powershell
npm install --prefix ..\typing-ui-tools playwright-core@1.56.1
$env:PLAYWRIGHT_CORE = (Resolve-Path ..\typing-ui-tools\node_modules\playwright-core).Path
$env:BROWSER = "chrome"
& $py -B tests/frontend/run.py
~~~

The browser suite deliberately tests invalid login and a simulated failed save. A 401 and a 503 can therefore appear during a successful test. Check the final exit status. See [engine checks](tests/core/README.md) for the standalone browser curriculum check. Linux and macOS users can substitute .venv/bin/python for the PowerShell Python variable and use their shell's environment variable syntax.

## Team and disclosure

| Member | Responsibility |
|---|---|
| Omar Samad | Backend, SQLite, API integration and coordination |
| Seerat Ahmad | UI and UX, instructional screens and frontend integration |
| Muhammad Kashif | Typing engine, scoring, practice generation and key guidance |

AI assistance was used for backend development, testing and documentation. It also assisted with frontend changes and packaging. Individual contributions should be verified against the team's Git history.
