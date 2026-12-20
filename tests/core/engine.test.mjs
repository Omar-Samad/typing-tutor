import test from "node:test";
import assert from "node:assert/strict";
import { createEngine, generateAdaptiveExercise } from "../../static/js/core/index.js";

const lesson = {
  result_id: "00000000-0000-4000-8000-000000000001",
  activity: "lesson", lesson_id: 1, practice: null, parent_result_id: null,
  text: "ffffffffff", words: [], seed: 0,
};
const timed = {
  ...lesson, activity: "practice", lesson_id: null, text: "", words: ["cat"],
  practice: { mode: "time", amount: 5, numbers: false, punctuation: false },
};
const type = (engine, key, now = 0) => engine.dispatch({ type: "type", key }, now);

test("exact 90% passes without marking the key as weak", () => {
  const engine = createEngine(lesson);
  for (let i = 0; i < 9; i++) type(engine, "f");
  assert.equal(engine.getResult(), null);
  type(engine, "j", 4000);
  const result = engine.getResult();
  assert.equal(result.passed, true);
  assert.equal(result.wpm, 27);
  assert.equal(result.raw_wpm, 30);
  assert.equal(result.accuracy, 90);
  assert.deepEqual(result.keys, [{ key: "f", correct: 9, incorrect: 1 }]);
  assert.throws(() => { result.keys[0].correct = 10; }, TypeError);
  type(engine, "f", 5000);
  assert.equal(engine.getResult(), result);
  assert.equal(generateAdaptiveExercise({ result, allowed_keys: ["f"], words: [], seed: 3 }), null);
});

test("80% generates a separate drill without recursion", () => {
  const engine = createEngine(lesson);
  for (const key of "ffffffffjj") type(engine, key);
  const result = engine.getResult();
  const options = { result, allowed_keys: ["f"], words: ["fox"], seed: 3 };
  const drill = generateAdaptiveExercise(options);
  assert.deepEqual(drill, { text: "ffffffffff", targets: ["f"] });
  const followup = createEngine({
    ...lesson, activity: "adaptive", lesson_id: null, parent_result_id: result.result_id,
    result_id: "00000000-0000-4000-8000-000000000003", text: drill.text,
  });
  for (const key of drill.text) type(followup, "j");
  assert.equal(followup.getResult().passed, null);
  assert.equal(followup.getResult().parent_result_id, result.result_id);
  assert.equal(generateAdaptiveExercise({ ...options, result: followup.getResult() }), null);
});

test("Words keeps corrected attempts against the expected key", () => {
  const engine = createEngine({
    ...timed, words: ["cat", "dog"], seed: 1,
    practice: { ...timed.practice, mode: "words", amount: 2 },
  });
  const initial = engine.getState();
  type(engine, "c");
  type(engine, "x");
  assert.equal(engine.dispatch({ type: "backspace" }, 1).expected_key, "a");
  for (const key of initial.text.slice(1)) type(engine, key, 4000);
  assert.equal(initial.typed, "");
  const result = engine.getResult();
  assert.equal(result.accuracy, 87.5);
  assert.equal(result.final_incorrect, 0);
  assert.equal(result.wpm, 21);
  assert.equal(result.raw_wpm, 24);
  assert.equal(result.keys[0].key, " ");
  assert.equal(result.keys.find(row => row.key === "a").incorrect, 1);
});

test("timed runs extend the passage and expire before processing the deadline key", () => {
  const engine = createEngine(timed);
  const prefix = "cat ".repeat(41);
  for (const key of prefix) type(engine, key, 100);
  assert.equal(engine.getState().text.split(" ").length, 100);
  assert.equal(engine.getState().typed, prefix);
  assert.equal(type(engine, "c", 5100).remaining_ms, 0);
  assert.equal(engine.getResult().target_length, prefix.length);
  assert.equal(engine.getResult().elapsed_ms, 5000);
});

test("ignored input, empty timed finish and cancellation never produce a save", () => {
  const engine = createEngine(timed);
  assert.equal(type(engine, "paste").status, "ready");
  engine.dispatch({ type: "backspace" }, 0);
  type(engine, "c", 100);
  engine.dispatch({ type: "backspace" }, 200);
  assert.equal(engine.dispatch({ type: "tick" }, 6000).status, "completed");
  assert.equal(engine.getResult(), null);
  const other = createEngine(lesson);
  type(other, "f", 2);
  assert.throws(() => type(other, "f", 1), RangeError);
  other.dispatch({ type: "cancel" }, 3);
  assert.equal(type(other, "f", 4).status, "cancelled");
  assert.equal(other.getResult(), null);
  other.dispose();
  other.dispose();
  assert.throws(() => type(other, "f"), /disposed/);
});

test("instant completion uses one millisecond and comparison is case sensitive", () => {
  const engine = createEngine({ ...lesson, text: "F" });
  type(engine, "f");
  assert.equal(engine.getResult().elapsed_ms, 1);
  assert.equal(engine.getResult().passed, false);
  assert.throws(() => createEngine({ ...lesson, lesson_id: 121 }), RangeError);
  assert.throws(() => createEngine({ ...lesson, seed: "0" }), TypeError);
});

test("drills filter before ranking, respect practice options and include weak spaces", () => {
  const options = {
    result: {
      activity: "practice", practice: timed.practice, target_length: 200,
      keys: [..."1.A c"].map(key => ({ key, correct: 1, incorrect: 5 })),
    },
    allowed_keys: [..."1.A cat"], words: ["cat", "car"], seed: 42,
  };
  const drill = generateAdaptiveExercise(options);
  assert.deepEqual(drill, generateAdaptiveExercise(options));
  assert.deepEqual(drill.targets, [" ", "c"]);
  assert.match(drill.text, /^[cat ]{60}$/);
  assert.match(drill.text, /c/);
  assert.match(drill.text, / /);
  assert.doesNotMatch(drill.text, /^ | $|  /);
  assert.equal(generateAdaptiveExercise({ ...options, allowed_keys: ["t"] }), null);
});
