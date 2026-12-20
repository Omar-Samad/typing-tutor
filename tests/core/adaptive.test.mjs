import assert from "node:assert/strict";
import test from "node:test";
import { generateAdaptiveExercise } from "../../static/js/core/index.js";

function drill(allowed, weak, length, seed = 0) {
  return generateAdaptiveExercise({
    result: {
      activity: "lesson", target_length: length,
      keys: [...weak].map(key => ({ key, correct: 3, incorrect: 2 })),
    },
    allowed_keys: [...allowed], words: ["ask", "fall", "fish", "cat"], seed,
  });
}

test("space drills use available letters even when symbols are taught", () => {
  const { text } = drill("1. f", " ", 42);
  assert.equal(text, "f f f f f f f f f f f");
});

test("early lessons exclude untaught keys and later lessons can use local words", () => {
  assert.match(drill("fj", "af", 20).text, /^[fj]{10}$/);
  assert.match(drill("asfk ", "a", 100).text, / ask /);
  assert.equal(drill("fj", "a", 20), null);
});

test("all eligible targets survive length limits and curriculum changes", () => {
  for (const length of [15, 21, 59, 120, 1500]) {
    for (const allowed of ["f", "fj ", "fj aslk", "fj aslkA1."]) {
      const result = drill(allowed, "fA .", length, length);
      assert.equal(result.text.length, Math.max(10, Math.min(60, Math.ceil(length / 2))));
      assert.ok([...result.text].every(key => allowed.includes(key)));
      assert.doesNotMatch(result.text, /^ | $|  /);
      for (const key of result.targets) assert.ok(result.text.includes(key));
    }
  }
  assert.throws(() => drill("f", "f", -1), RangeError);
});
