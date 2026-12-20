# API guide

See [practice expansion 0.2.0](practice-content.md) for exact content formats, category filters and errors. Legacy four-field practice settings remain valid. Expanded clients send all eight fields. Apply the explicit v2 migration before serving existing installations.

Use the same origin and prefix each path with `/api/v1`. Responses wrap success in `data` and failure in `error` with code, message and optional field. For every POST use JSON, the session cookie and the current X-CSRF-Token header. Refresh the token from the login and logout responses. Never send a user ID.

| Method and path | Input or result |
|---|---|
| GET /session | Current public account details or null and a CSRF token |
| POST /register | full_name, username, email, password, confirm_password. Returns 201, stays signed out |
| POST /login | identifier and password |
| POST /logout | Empty JSON object |
| GET /lessons | Ordered catalog and completion markers |
| GET /lessons/1 | Exercise text, key sets, instructions and completion |
| GET /words | Flat word list for legacy clients |
| GET /practice/content?content_type=words&difficulty=medium | Classified words and revision |
| GET /practice/content?content_type=stories&difficulty=easy&limit=20&offset=0 | Authored catalog page |
| GET /practice/content/story-001 | Exact authored text and revision |
| POST /results | Completed engine result, including expected-key counts |
| GET /progress | Completed IDs, count, total and first gap |
| GET /dashboard | Completion, resume ID and practice count |
| GET /history?limit=20&offset=0 | Newest attempts and next offset |
| GET /keys | Per-character totals and accuracy |
| GET /bests | Best qualifying score per configuration |
| GET /leaderboard?mode=time&amount=30&numbers=false&punctuation=false | Top 20 for these exact settings |

Only session, registration and login are available anonymously. For exercise screens, use the exports of static/js/core/index.js. Pass the unmodified completed engine result to POST /results. Generate a fresh UUID v4 for each run. Retry a lost response using the same ID and body. Creation returns 201, an identical retry returns 200, and conflicting reuse returns 409. Save a drill after its source attempt and include the source ID as parent_result_id.

A 401 requires login or indicates invalid credentials. A 403 indicates a CSRF or origin failure. A 404 can indicate an inaccessible parent attempt. Display field feedback on 422. A 503 indicates an unavailable resource. Never display raw errors as HTML.

See tests/integration/replay.mjs for engine inputs and tests/integration/test_journey.py for an executable request sequence.
