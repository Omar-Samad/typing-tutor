import test from "node:test";
import assert from "node:assert/strict";
import {
  createEngine, createPracticeSession, selectContent, validateCollection,
  generateAdaptiveExercise, passageWords,
} from "../../static/js/core/index.js";

const revision = "b".repeat(64);
const sample = (id, text, difficulty = "medium") =>
  ({ id, text, title: "Sample", category: "test", difficulty });
const collection = {
  schema_version: 1, content_type: "stories",
  items: [sample("story-001", "One. Two!"), sample("story-002", "Then 3."), sample("story-003", "Go.", "easy")],
};
function config(mode = "passage", kind = "stories") {
  const random = kind === "words";
  return {
    activity: "practice", result_id: crypto.randomUUID(), parent_result_id: null,
    lesson_id: null, seed: 7, words: random ? ["red", "blue"] : [],
    text: random ? "" : "One. Two!",
    practice: {
      mode, amount: mode === "passage" ? null : 5,
      content_type: kind, content_id: random ? null : {
        sentences: "sentence-0001", paragraphs: "paragraph-001", stories: "story-001",
      }[kind],
      content_revision: revision, difficulty: "medium",
      numbers: random ? false : null, punctuation: random ? false : null,
    },
  };
}
const type = (engine, key, time = 0) => engine.dispatch({ type: "type", key }, time);

test("selection defaults to medium, excludes the previous ID and never changes difficulty", () => {
  const first = selectContent(collection, { seed: 10 });
  assert.equal(first.difficulty, "medium");
  assert.notEqual(selectContent(collection, { seed: 10, previousId: first.id }).id, first.id);
  assert.equal(selectContent(collection, { seed: 10, difficulty: "easy" }).id, "story-003");
  assert.throws(() => selectContent(collection, { seed: 10, difficulty: "hard" }), RangeError);
});

test("strict library validation rejects bad headers, IDs, duplicates and malformed text", () => {
  for (const items of [[], [collection.items[0], collection.items[0]], [sample("story-000", "ok")],
    [sample("story-003", "bad  spacing")], [sample("story-002", "wrong", "unknown")]]) {
    assert.throws(() => validateCollection("stories", { ...collection, items }), RangeError);
  }
  assert.throws(() => validateCollection("stories", { ...collection, schema_version: 2 }));
  assert.throws(() => validateCollection("sentences", collection));
});

test("published word pools retain file order, with no difficulty mixing", () => {
  const items = ["red", "green", "blue"].map((text, i) => ({
    text, id: "word-000" + (i + 1), difficulty: i === 1 ? "hard" : "medium",
  }));
  assert.deepEqual(selectContent({ content_type: "words", schema_version: 1, items }), ["red", "blue"]);
});

for (const kind of ["sentences", "paragraphs", "stories"]) {
  test(kind + " complete once with exact metadata, order and historical accuracy", () => {
    const options = config("passage", kind);
    const engine = createEngine(options);
    assert.equal(engine.getState().remaining_ms, null);
    type(engine, "o", 10);
    engine.dispatch({ type: "backspace" }, 11);
    for (const key of options.text) type(engine, key, 3010);
    const result = engine.getResult();
    assert.deepEqual(result.practice, options.practice);
    assert.equal(result.wpm, 36);
    assert.equal(result.raw_wpm, 40);
    assert.equal(result.accuracy, 90);
    assert.equal(result.passed, null);
    assert.equal(result.incorrect_attempts, 1);
    type(engine, "x", 3020);
    assert.equal(engine.getResult(), result);
  });

  test(kind + " extend in order and respect the first-key deadline", () => {
    const engine = createEngine(config("time", kind));
    engine.dispatch({ type: "tick" }, 10000);
    for (const key of "One. Two! ".repeat(15)) type(engine, key, 11000);
    assert.equal(engine.getState().expected_key, "O");
    type(engine, "x", 16000);
    assert.equal(engine.getResult().elapsed_ms, 5000);
    assert.equal(engine.getResult().final_correct, 150);
    assert.equal(engine.getResult().total_attempts, 150);
  });

  test(kind + " support local whole-token practice without submitting invalid metadata", () => {
    const engine = createEngine(config("words", kind));
    assert.equal(engine.getState().text, "One. Two! One. Two! One.");
    for (const key of engine.getState().text) type(engine, key);
    assert.equal(engine.getLocalResult().accuracy, 100);
    assert.equal(engine.getResult(), null);
  });
}

test("whole-token boundary supports multiple sources and wraps without reordering", () => {
  assert.equal(passageWords(["A b.", "C d!"], 5), "A b. C d! A");
  assert.throws(() => passageWords([], 3));
});

test("restart and next invalidate old callbacks, clear mistakes and replace IDs", () => {
  const options = config("time");
  const session = createPracticeSession(options);
  const old = session.current;
  type(session, "x");
  assert.ok(session.restart());
  assert.equal(session.getState().text, options.text);
  assert.equal(session.getState().stats.total_attempts, 0);
  assert.equal(session.getState().remaining_ms, 5000);
  assert.equal(session.dispatch({ type: "tick" }, 6000, old), null);
  assert.equal(old.getResult(), null);
  const items = collection.items.map(row => ({ ...row, content_revision: revision }));
  assert.ok(session.nextTest(items));
  assert.equal(session.getState().text, "Then 3.");
  type(session, "T");
  assert.ok(session.nextTest(items));
  assert.equal(session.getResult(), null);
  assert.equal(session.getState().status, "ready");
  type(session, "O");
  session.dispatch({ type: "tick" }, 5000);
  assert.notEqual(session.getResult().result_id, options.result_id);
  assert.deepEqual(session.getResult().practice, options.practice);
  session.dispose();
  session.dispose();
});

test("expanded random words preserve flags and restart exactly in both modes", () => {
  for (const mode of ["words", "time"]) {
    for (const numbers of [true, false]) for (const punctuation of [true, false]) {
      const options = config(mode, "words");
      Object.assign(options.practice, { numbers, punctuation });
      const session = createPracticeSession(options);
      const initial = session.getState().text;
      type(session, "x");
      session.restart();
      assert.equal(session.getState().text, initial);
      assert.ok(session.nextTest());
      assert.notEqual(session.getState().text, initial);
      for (const key of session.getState().text) type(session, key);
      session.dispatch({ type: "tick" }, 5000);
      assert.deepEqual(session.getResult().practice, options.practice);
    }
  }
});

test("authored drills preserve source punctuation and never add unseen keys", () => {
  const result = { activity: "practice", practice: config().practice, target_length: 12,
    keys: [{ key: "!", correct: 0, incorrect: 5 }, { key: "A", correct: 6, incorrect: 0 }] };
  const drill = generateAdaptiveExercise({ result, allowed_keys: [..."A!xyz "], words: ["xyz"], seed: 0 });
  assert.deepEqual(drill.targets, ["!"]);
  assert.match(drill.text, /^[!A]+$/);
});

test("rejects partial settings, wrong passage IDs and unsupported flag combinations", () => {
  const options = config();
  for (const patch of [
    { difficulty: "expert" }, { content_revision: "stale" }, { content_id: "sentence-0001" },
    { numbers: true }, { punctuation: false }, { amount: 5 }, { extra: null },
    { mode: "time", amount: 4 }, { mode: "time", amount: 3601 },
  ]) {
    assert.throws(() => createEngine({ ...options, practice: { ...options.practice, ...patch } }), RangeError);
  }
  assert.throws(() => createEngine(config("passage", "words")), RangeError);
  assert.throws(() => createEngine({ ...options, text: "" }), RangeError);
});

test("an unavailable alternative keeps the original run, cancellation never saves it", () => {
  const session = createPracticeSession(config());
  const owner = session.current;
  type(session, "O");
  assert.equal(session.nextTest([collection.items[0]]), false);
  assert.equal(session.current, owner);
  assert.equal(session.getState().typed, "O");
  session.dispatch({ type: "cancel" }, 1);
  assert.equal(session.getLocalResult(), null);
  assert.equal(session.getResult(), null);
  session.restart();
  assert.equal(session.getState().typed, "");
  assert.equal(session.getState().elapsed_ms, 0);
  const single = config("words", "words");
  single.words = ["one"];
  assert.equal(createPracticeSession(single).nextTest(), false);
});
