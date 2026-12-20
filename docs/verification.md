# Verification record

On 20 December 2026 a local Windows review build combined backend 4df1fe3 and core logic 5d7beb9 without modifying either branch. The review build used a new CPython 3.14 environment, bundled Windows x64 wheels and Node 24. All dependencies installed with the package index disabled.

| Suite | Passed | Failed |
|---|---:|---:|
| Backend | 46 | 0 |
| Core | 34 | 0 |
| Integration | 2 | 0 |

The engine replay used actual JavaScript modules and synthetic keystrokes. It exercised one passing lesson, a failed repeat with corrected errors, a targeted drill, and eight practice configurations. The Flask test client checked saved scores, retry after application recreation, history, rankings and isolation between two accounts. The backend suite also submitted all 120 lesson definitions. The original word selection is attributed to the core contributor in practice.js.

## Checks before final delivery

- Review each batch of ten lessons for clarity, typing progression and appropriate finger guidance. Structural validation cannot establish teaching quality.
- Connect the frontend and repeat account, lesson, practice and logout journeys in Chrome, Edge and Firefox. Check typing focus, Shift guidance, paste handling, error visibility, restart, timing after tab changes, keyboard navigation and zoom.
- Test on another Windows machine with internet disconnected. Use a new database. Verify no external runtime resources are needed. Record versions, results and limitations.
- Confirm required dependency packaging, video duration and AI disclosure with the instructor. Verify the work distribution with all three members. Use one submitter for the verified final ZIP, publicly accessible narrated demonstration URL and work_distribution.pdf.
