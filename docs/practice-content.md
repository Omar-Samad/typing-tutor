# Offline practice contract 0.2.0

Backend contract, 20 December 2026. The Flask service supports the expanded format and the earlier two-mode format. Coordinate client changes with Kashif and Seerat before enabling new controls.

## Storage format

Keep data/lessons.json unchanged. Each UTF-8 JSON file under data/practice/ contains exactly schema_version (integer 1), content_type (filename stem) and items (nonempty array). Reject malformed JSON, duplicate keys, extra or missing fields, nulls and wrong types. Format version is independent of SQLite user_version.

| File | Full ID pattern | Release count | Max text characters |
|---|---|---:|---:|
| words.json | word-[0-9]{4} | 5000 | 20 |
| sentences.json | sentence-[0-9]{4} | 1000 | 500 |
| paragraphs.json | paragraph-[0-9]{3} | 300 | 2500 |
| stories.json | story-[0-9]{3} | 150 | 12000 |

Use positive, stable, globally unique IDs independent of array positions. Within a file reject duplicate text. All item fields are required strings. Difficulty is easy, medium or hard. Word text matches [a-z]{1,20}. Authored items add title (1â€“100 printable characters, trimmed and nonblank) and category ([a-z0-9_]{1,50}). Authored text uses nonempty printable US ASCII, single spaces between words and no edge spaces. Preserve exact case and punctuation. Confirm these proposed limits and single-line story format with the supplier. Example test files follow.

```json
{"schema_version":1,"content_type":"words","items":[{"id":"word-0001","difficulty":"easy","text":"apple"}]}
```

```json
{"schema_version":1,"content_type":"stories","items":[{"id":"story-001","difficulty":"medium","title":"The gate","category":"daily_life","text":"We ran. The gate was open."}]}
```

Allow small fixtures in tests. Verify exact totals and all difficulties before release. Validate independently at startup. Bad collections must leave unrelated features available. Load only fixed paths and resolve IDs through a validated index. Compute content_revision as lowercase SHA-256 hex over exact UTF-8 passage text or the ordered difficulty-filtered word pool joined with LF and no trailing LF. Clients echo this value unchanged.

## Authenticated API under /api/v1

Keep current session, CSRF, no-store and data/error envelopes. Reject unknown, repeated or invalid parameters with 422. Catalog difficulty defaults to medium.

- GET /practice/content?content_type=words&difficulty=easy returns data containing content_type, difficulty, content_revision and words (full filtered string array in file order for seeded generation).
- GET /practice/content?content_type=stories&difficulty=medium&limit=20&offset=0 returns data containing content_type, difficulty, items and next_offset. Each summary has id, title, category, difficulty, character_count and content_revision. File order, limit 1â€“100, offset 0â€“1000000, defaults 20 and 0. No more pages means null. An empty filter returns an empty array.
- GET /practice/content/story-001 returns data containing content_type and item (summary plus text). Authored content only. Missing ID returns 404. Unavailable collection returns 503. Never silently change difficulty.
- GET /words keeps data.words, a flat array in file order. Prefer validated new words. Fall back to data/words.json only when the new file is absent. Keep legacy use unclassified.

## POST /results

Keep the outer result format. Expanded practice uses exactly these eight fields. The example digest illustrates format only.

```json
{"mode":"time","content_type":"words","difficulty":"medium","content_id":null,"content_revision":"0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef","amount":30,"numbers":false,"punctuation":false}
```

| mode | content_type | amount | content_id | numbers and punctuation |
|---|---|---|---|---|
| time | words | 5â€“3600 seconds | null | independent booleans |
| words | words | 1â€“1000 tokens | null | independent booleans |
| time | sentences, paragraphs or stories | 5â€“3600 seconds | required | both null |
| passage | sentences, paragraphs or stories | null | required | both null |

Require explicit difficulty and revision. Reject other combinations and partial mixes. Accept the old four-field object (mode, amount, numbers, punctuation) as legacy only. Preserve its summary shape. New summaries echo all eight fields. Lessons and drills retain null practice.

For timed authored runs, the server validates a sequence repeating the selected text with one ASCII space between copies until expiry. Generate incrementally. Passage uses the selected text once, ends at its last position and measures elapsed milliseconds from the first printable key. Keep the current counters, historical errors, net/raw WPM and accuracy. Validate exact elapsed duration for Time and exact target length for Passage. Check expected-key frequencies against the authored text or timed prefix, allowing extra corrected attempts. Reject inconsistent metadata and scores. Adaptive drills from authored runs use only the source character set. Keep raw keystrokes private.

Restart reuses the seed and pool or exact passage. Next Test selects a different eligible ID or a seed yielding different text. If unavailable, explain and offer Restart. Cancel and dispose old runs. Allocate a fresh UUID v4 per run. Submit only a finished result once. Never submit skipped or incomplete runs. Aggregate counters cannot prove what happened in the browser.

For an authenticated owner, identical retries return 200 and the saved summary even if the library changed. Changed payload under the same ID returns 409 result_conflict. New submissions with stale revisions return 409 content_changed. Missing authored IDs return 404. Validate before insertion and save attempt and key rows atomically with 201.

## History and fair comparisons

GET /history retains limit and offset. Optional practice filters are mode, content_type, difficulty, content_id, content_revision, amount, numbers and punctuation. Any such filter restricts to practice. Accept partial filters, reject contradictions. Use lowercase true/false, canonical positive decimal amounts and omit null fields. legacy=true selects unclassified attempts with optional old settings. Unfiltered history includes lessons and drills.

GET /bests returns one eligible score per exact category. GET /leaderboard requires all non-null settings of an expanded configuration. Four-parameter requests target legacy only. Preserve historical categories after library edits. Group both reports by legacy status, mode, type, difficulty, ID, revision, amount and both flags. Compare only the exact passage revision, never by length alone. Require at least 90% unrounded accuracy. Sort by descending net WPM, descending accuracy, earliest UTC timestamp then lowest internal attempt ID. Show 20 distinct accounts at most and expose only rank, username, WPM and accuracy.


## Integration handoff

Kashif should support finite authored text in Passage, the repeated prefix in Time, selected difficulty pools, exact settings in results, and restart/cancellation tests. Do not send authored text through the random word generator. Use the synthetic stories.json and passage-request.json under tests/integration/fixtures for a known answer. The backend cannot prove actual keystrokes or detect an abandoned client run presented as a completed one.

Seerat should show difficulty and content selectors, pagination, the selected title, elapsed time for Passage, and historical configuration labels. Hide inapplicable controls. Disable empty pools. Handle stale selection separately from a lost save response. Remove interactive virtual keyboards and retain a static finger guide in Fundamentals. The lesson finger_map metadata stays compatible with earlier clients.

Omar should validate the supplier export, coordinate the category parameters, and rerun the integrated browser journeys with the revised engine and screens. Do not publish actual account data or local backups.
