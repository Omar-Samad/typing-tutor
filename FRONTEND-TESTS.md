# Verification · 20 December 2026

Ran in the separate integration workspace with Python 3.14.3 and Node 24.18.0. Run from the checkout root after setup. Use the same PowerShell session with $py from FRONTEND-INTEGRATION.md. Browser tools are for testing only. Install locally outside the repository once. Chrome and Edge must be installed for their respective commands.

~~~powershell
& $py -B -m unittest discover -s tests/backend
& $py -B -m unittest discover -s tests/integration -v
node --test --test-isolation=none "tests/core/*.test.mjs"
node tests/core/check-curriculum.mjs
& $py -B -m flask --app app check-practice
npm install --prefix ..\typing-ui-tools playwright-core@1.56.1
$env:PLAYWRIGHT_CORE = (Resolve-Path ..\typing-ui-tools\node_modules\playwright-core).Path
$env:BROWSER = 'chrome'
& $py -B tests/frontend/run.py
$env:BROWSER = 'msedge'
& $py -B tests/frontend/run.py
~~~

| Check | Actual result |
|---|---|
| Backend | 65 passed |
| Integration | 3 passed, no skips on rerun |
| Core | 41 passed on rerun |
| Curriculum | 120 lessons, 95 keys and 4,752 drill checks passed |
| Library | 5,000 words, 1,000 sentences, 300 paragraphs and 150 stories validated |
| Chrome 159.0.8154.59 | Passed |
| Edge 159.0.4402.72 | Passed |
| Firefox | Not installed, untested |

Initial core run lacked legacy data/words.json and one integration check skipped. Both suites were rerun with the legacy file in the isolated copy. No team source changes were required.

Browser tests use a temporary SQLite database and restrict page requests to the local server. Expected 401 from an invalid login and a simulated lost response (503) test validation and retry with the same result ID. Checked registration, protected pages, logout, separate accounts, dashboard, static guide, catalog count, representative lessons, keyboard focus and Tab, paste prevention, colors, corrections, adaptive drills, custom bounds, combined flags, five-second timed expiry, random restart and skip, three difficulties, passage saves for all three authored types, scrolling, personal best, filtered history and server rankings. Viewport overflow checks at 375, 768 and 1366 pixels. The curriculum check is automated, not a manual walkthrough of every lesson.

Real timed stories show the preview warning. A separate read-only test fixture supplies only the initial timed story view. No timed authored completion has been verified. This is not a physical disconnected-network, assistive-technology or mobile-device test. Preset combinations and every individual library item were not manually typed.
