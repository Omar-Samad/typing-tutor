# Typing engine checks

Run from the project root with Node 24. The unit suite only needs this branch.

```powershell
node --test --test-isolation=none tests/core/*.test.mjs
```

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
