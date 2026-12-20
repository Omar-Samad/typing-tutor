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
- Repeat the integrated journey in Edge and Firefox. Check timing after tab changes, keyboard navigation and zoom.
- Test on another Windows machine with internet disconnected. Use a new database. Verify no external runtime resources are needed. Record versions, results and limitations.
- Confirm required dependency packaging, video duration and AI disclosure with the instructor. Verify the work distribution with all three members. Use one submitter for the verified final ZIP, publicly accessible narrated demonstration URL and work_distribution.pdf.


## Practice expansion verification, 20 December 2026

Tested on feature/backend with small synthetic collections and disposable SQLite files. Legacy engine replay used an isolated copy of core b99cbac and its word list through TUTOR_TEST_ENGINE and TUTOR_TEST_WORDS. Direct API tests covered all eight valid mode/type combinations. Passage integration exercised catalog selection, result persistence, application restart, repeat submission, private history and public category ranking. Migration tests included a populated v1 database, backup checks, forced rollback and a second invocation.

The initial synthetic review preceded the full-library check below.


## Integrated backend review, 20 December 2026

An isolated copy of merge 6968156 included the restored backend expansion, all eight untracked files and the merged frontend. Testing used disposable databases. No existing installation was migrated.

| Check | Result |
|---|---|
| Backend | 65 passed |
| Integration | 3 passed including engine replay and passage lifecycle |
| Core in this checkout | 34 passed |
| Curriculum | 120 lessons, 95 keys and 4,752 drill checks passed |
| Release library | 5,000 words, 1,000 sentences, 300 paragraphs and 150 stories validated |
| Chrome 159.0.8154.59 | Browser journey passed |

Chrome covered accounts, isolation, lessons, adaptive practice, random words, timed expiry, passage saves, restart, skipping, retry, history and rankings. The invalid login and simulated lost response intentionally produced 401 and 503 responses. See the [browser test instructions](../FRONTEND-TESTS.md) for setup. The separate frontend review used a different core revision.

Passage currently runs through a fixed-text compatibility adapter. Timed authored practice remains preview-only. A fixture checked its initial display only. Native timed completion, a physical offline installation and a live database migration remain unverified.
