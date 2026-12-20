import assert from "node:assert/strict";
import test from "node:test";
import { createEngine } from "../../static/js/core/index.js";
import { replay } from "./replay.mjs";

const lesson = {
  result_id: "00000000-0000-4000-8000-000000000001",
  activity: "lesson", lesson_id: 1, parent_result_id: null, practice: null,
  text: "ffffffffff", words: [], seed: 3,
};
const practice = {
  ...lesson, activity: "practice", lesson_id: null, text: "", words: ["cat", "dog"],
  practice: { mode: "words", amount: 2, numbers: false, punctuation: false },
};

test("rejects unexpected settings and IDs that would serialize with the wrong type", () => {
  assert.throws(() => createEngine({
    ...practice, practice: { ...practice.practice, user_id: 1 },
  }), RangeError);
  assert.throws(() => createEngine({ ...lesson, lesson_id: "1" }), TypeError);
  assert.throws(() => createEngine({
    ...lesson, activity: "adaptive", lesson_id: null, parent_result_id: [lesson.result_id],
  }), TypeError);
});

test("replaying a correction produces an exact, repeatable JSON request", () => {
  const inputs = ["c", "x", "Backspace", ..."at dog"];
  const result = replay(practice, inputs, 4000);
  assert.deepEqual(JSON.parse(JSON.stringify(result)), {
    result_id: practice.result_id, activity: "practice", practice: practice.practice,
    lesson_id: null, parent_result_id: null, elapsed_ms: 4000, target_length: 7,
    final_correct: 7, final_incorrect: 0, correct_attempts: 7, incorrect_attempts: 1,
    total_attempts: 8, wpm: 21, raw_wpm: 24, accuracy: 87.5, passed: null,
    keys: [..." acdgot"].map(key => ({ key, correct: 1, incorrect: key === "a" ? 1 : 0 })),
  });
  assert.deepEqual(replay(practice, inputs, 4000), result);
});

test("a restarted session keeps its passage and resets all progress", () => {
  const first = createEngine(practice);
  first.dispatch({ type: "type", key: "x" }, 10);
  first.dispatch({ type: "cancel" }, 20);
  const restart = createEngine({ ...practice, result_id: "00000000-0000-4000-8000-000000000002" });
  assert.equal(restart.getState().text, first.getState().text);
  assert.equal(restart.getState().stats.total_attempts, 0);
  assert.equal(restart.dispatch({ type: "type", key: "Shift" }, 30).status, "ready");
  assert.equal(first.getResult(), null);
});

test("multiple timed chunks preserve counts and a delayed tick clamps the clock", () => {
  const engine = createEngine({
    ...practice, words: ["a"], practice: { ...practice.practice, mode: "time", amount: 3600 },
  });
  for (const key of "a ".repeat(151)) engine.dispatch({ type: "type", key }, 100);
  assert.equal(engine.getState().text.split(" ").length, 200);
  engine.dispatch({ type: "tick" }, 3605000);
  const result = engine.getResult();
  assert.equal(result.elapsed_ms, 3600000);
  assert.equal(result.final_correct, 302);
  assert.equal(result.keys[0].correct, 151);
  engine.dispatch({ type: "tick" }, 3606000);
  assert.equal(engine.getResult(), result);
});
