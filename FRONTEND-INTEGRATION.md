# Seerat Ahmad · Frontend integration

This is one overlay for the repository root. Read COMMIT-GUIDE.md before extraction. MANIFEST.md compares against the earlier Seerat build. Use a clean working tree and review collisions first. The package contains no database, engine, backend, lesson data or practice library.

## Required from teammates

* Omar must supply the expanded app package (including practice_content.py, practice_config.py, reports, result validation and schema v2), requirements.txt, data/lessons.json and the approved data/practice/{words,sentences,paragraphs,stories}.json. The tested backend included local changes still absent from published main at inspection. A fresh main checkout alone cannot reproduce these tests. Do not copy private work or stage these dependencies with the frontend.
* Kashif must supply static/js/core including index.js, engine.js and its imports. Tested against b1859a3ae566bb2ed397ee033d993769495fe570. The team suites also need tests/core, tests/backend, tests/integration and legacy data/words.json. For these suites we used the legacy file from the earlier integration copy.
* Use a team-approved base with both dependencies integrated. Wait for the team to publish missing prerequisites before expecting a clean install on another machine.

## Setup in Windows PowerShell

From the integrated repository root with Python (tested 3.14.3) and pip available, create a separate environment outside the checkout. Installation needs packages available locally or a network connection. The app itself only needs loopback after setup.

~~~powershell
python -m venv ..\typing-ui-env
$py = (Resolve-Path ..\typing-ui-env\Scripts\python.exe).Path
& $py -m pip install -r requirements.txt
& $py -m flask --app app check-practice
~~~

For an existing v1 installation stop the server, make a separate backup and run `& $py -m flask --app app migrate-db` with Omar's migration available before continuing. For a fresh installation or v2 use the following commands.

~~~powershell
& $py -m flask --app app init-db
& $py frontend.py
~~~

Open http://127.0.0.1:5000 and register locally. Keep instance/ private. Stop with Ctrl+C. Use a physical US QWERTY keyboard. The typing area accepts printable ASCII and Backspace. Tab moves between controls.

## What changed

* Shared Graphite Amber layout, local brand icon, authentication, dashboard and navigation. Fundamentals has a static home-position illustration and finger assignments. The 120 lesson links, completion status and adaptive drills use the team APIs. Remove keyboard.js and keyboard.css as described in the guide.
* Time offers 15, 30, 60 or 5–3600 seconds. Words offers 10, 30, 50, 100 or 1–1000 words. Apply custom values before typing. Easy, Medium (default) and Hard load the corresponding bank. Number and punctuation switches are independent for random words. Authored material uses null switches and exact text. Passage has no limit and null amount.
* Practice and reports share the catalog. GET /api/v1/practice/content supplies filtered banks or ordered metadata pages. Detail by ID is checked against the revision. Next Test steps to the next listed item with wraparound or requests a new engine seed for random words. Restart reuses the seed and exact input. Each start gets a new result UUID. Skips dispose the active engine and cancel its animation frame. Only completed results go to POST /api/v1/results. Retry preserves the UUID.
* Live speed, accuracy, timer, character or word progress, auto-scroll and white/red feedback with an amber caret. Results show net and raw WPM, accuracy, attempts in error, correct and incorrect final characters, duration, category, best status and applicable personalized exercises. Progress includes lesson completion, bests, paged history and accuracy by key. History and local rankings use exact backend categories including difficulty, flags, ID and full revision where applicable. The UI abbreviates the revision for display. Older unclassified scores have separate legacy filters. Rankings and bests come from the server.

## Engine compatibility and remaining work

session.js tries the expanded practice configuration first. The current core rejects extra fields. Random modes use its four-field interface with the server-filtered word bank. Passage uses the engine's existing finite lesson operation internally with local lesson ID 1. The adapter maps only the envelope back to practice with null lesson ID and pass status before saving. No lesson record is submitted. Scoring, completion, timing and key counts remain engine-owned. This temporary mapping needs Kashif's review. Retire it when native support lands.

**Timed sentences, paragraphs and stories are preview-only with this core.** Kashif needs to support authored text in timed practice, define exhaustion behavior and accept expanded metadata. No client-side countdown or fabricated result substitutes for it. The read-only browser fixture verifies only the future initial view. Kashif should align the separate story validator (paragraphs array) with Omar's text field. This UI consumes Omar's validated detail response. The current adaptive generator filters authored practice targets to lowercase and spaces when the two switches are null. Kashif owns broader targeting. The browser test expects the present preview warning and should be updated when native support ships.
