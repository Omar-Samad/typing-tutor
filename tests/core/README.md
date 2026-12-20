# Typing engine checks

Run from the project root with Node 24. The unit suite only needs this branch.

```powershell
node --test --test-isolation=none tests/core/*.test.mjs
```

## Expanded practice

Run `node tests/core/check-practice.mjs path/to/data/practice` against the
backend library. The default is `data/practice`. This verifies all four
release counts, selects each difficulty and types every complete passage.
No data is downloaded or submitted. Small test fixtures are only for unit tests.

Import the following functions from `/static/js/core/index.js`.

- `validateCollection(type, data)` checks one decoded version 1 file and
  returns frozen records. A malformed collection throws. The server must still
  check duplicate JSON field names before decoding. Legacy draft arrays are
  separate from this interface.
- `selectContent(data, { difficulty, seed, previousId })` defaults to medium.
  It returns the ordered word pool or a single matching authored record.
  A seeded choice excludes the previous ID whenever possible. A missing level
  throws. Raw file records do not contain the server's revision.
- In the site, load `/api/v1/practice/content` by content_type and difficulty.
  For words use the returned words and revision. For authored types page
  through summaries, then fetch `/api/v1/practice/content/{id}` and use the
  exact item text and revision. Do not pass summaries as complete records.

### Engine settings

Use `createEngine(config)` for one run. The existing four-field legacy practice
object remains supported. Expanded settings must include all eight fields.

```js
const config = {
  activity: "practice", result_id: crypto.randomUUID(), lesson_id: null,
  parent_result_id: null, seed: 42, text: item.text, words: [],
  practice: {
    mode: "passage", amount: null, numbers: null, punctuation: null,
    content_type: "stories", difficulty: item.difficulty,
    content_id: item.id, content_revision: item.content_revision
  }
};
```

| Source | Mode | Amount | Text behavior |
|---|---|---|---|
| words | time | 5–3600 seconds | Extend by 50 tokens |
| words | words | 1–1000 tokens | Exact count |
| sentences, paragraphs, stories | passage | null | Full text once |
| sentences, paragraphs, stories | time | 5–3600 seconds | Repeat the selected text with one space between copies |
| sentences, paragraphs, stories | words | 1–1000 tokens | Local only, no API submission |

For words pass empty text, the filtered string array, null content_id and
two independent boolean flags. For authored content both flags must be null.
Keep case, punctuation, numbers and order exactly as received. Timed runs
append before the cursor reaches the end and never fetch mid-run.
Authored drills are limited to expected keys actually encountered.

For local authored Words, the selected passage wraps if too short and stops
at the last requested whole token if too long. Attached punctuation stays
with the token. The helper `passageWords([first, second], count)` can also
join multiple passages in order. The current server rejects authored Words
and the frontend disables that combination. Only `getLocalResult()` exposes
its score. Never POST a local-only result.

### Restart and Next Test

```js
const session = createPracticeSession(config);
const owner = session.current;
const tick = () => session.dispatch({ type: "tick" }, performance.now(), owner);
session.restart();
session.nextTest(fullItems);
session.dispose();
```

Capture a fresh owner for each new run. Old callbacks return null when passed
their original owner. Stop the previous animation frame and keep one input
listener. Restart reproduces the seed and source. Next takes full same-type
API items for authored tests or no arguments for words. It returns false if
there is no different text, leaving the current run intact. Offer Restart.
Successful replacements dispose the old run, allocate a fresh ID and wait
for the first printable key. Use the new result's own practice metadata.
The existing UI can continue replacing individual engines itself.

The lifecycle is ready, running, then completed or cancelled. No engine
creates timers or DOM listeners. Scoring and expected-key counters are shared
with lessons. On completion POST the immutable `getResult()` once if non-null.
It preserves result_id, activity, lesson_id, parent_result_id, practice,
elapsed_ms, target_length, final_correct, final_incorrect, correct_attempts,
incorrect_attempts, total_attempts, wpm, raw_wpm, accuracy, passed and sorted
keys. Practice has null passed and no raw input log. Retries use the same ID.

## Full course

The course check needs the backend team's complete lesson file. It accepts a
path to a separate checkout. Omit the path when data/lessons.json is present.

```powershell
node tests/core/check-curriculum.mjs ../backend/data/lessons.json
```

The check types every lesson with a synthetic clock, verifies the expected
key and perfect score, then simulates each taught key as a weak key. It checks
that every drill contains its target and uses only keys introduced so far.
It does not assess the quality of the lesson prose or teaching instructions.

Add `--json` to emit synthetic results for an isolated test database. Each
run creates fresh result IDs. The script makes no HTTP requests.

For a browser check, copy only these files into a temporary directory,
keeping their paths. Serve that directory with
`python -m http.server 8000 --bind 127.0.0.1` and open
[the browser check](http://127.0.0.1:8000/tests/core/browser-check.html).
Stop the server with Ctrl+C.

- `static/js/core/` with all engine modules
- `data/words.json` and `data/lessons.json`
- `tests/core/browser-check.html` and `tests/core/curriculum.mjs`

## Connecting the exercise screen

Import the named exports from `/static/js/core/index.js`. Use a fresh
`crypto.randomUUID()` per run and a uint32 seed. Pass the server's word
array only for practice. See `engine.test.mjs` for all three configurations.

1. Render `engine.getState()`. Call `keyGuide(state.expected_key)` only
   when a key is expected. Use the returned physical code, finger and Shift code.
2. Send printable input, Backspace and timer ticks through `dispatch(action,
   performance.now())`. Filter shortcuts, repeats, composition and paste in
   the UI. Use a single animation loop and refresh when visibility returns.
3. On the first transition to completed, stop the loop. Save a non-null
   `getResult()` once. Retry the identical payload after a lost response.
   Empty timed attempts have no result. Show a provisional speed for very
   short runs and round only for display.
4. For a saved lesson or practice result, call `generateAdaptiveExercise`
   with that result, allowed keys, local words and seed. Offer a drill only
   when the return value is non-null. Use the saved ID as its parent.
5. Cancel unfinished runs, remove listeners and dispose the engine before
   leaving. A restart uses the same seed with a new ID.

## Checking persistence

In a backend checkout containing the integration tests, set
`TUTOR_TEST_ENGINE` and `TUTOR_TEST_WORDS` to absolute paths to this branch's
`static/js/core/index.js` and `data/words.json`. Run
`python -m unittest discover -s tests/integration -v` from the backend root.
Confirm the engine-to-storage test actually runs. It requires Node on PATH.
