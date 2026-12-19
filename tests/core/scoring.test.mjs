import assert from "node:assert/strict";
import test from "node:test";
import { calculateStats } from "../../static/js/core/scoring.js";

const empty = {
  final_correct: 0, final_incorrect: 0,
  correct_attempts: 0, incorrect_attempts: 0, elapsed_ms: 0,
};

test("30 seconds with five uncorrected errors", () => {
  const stats = calculateStats({
    final_correct: 120, final_incorrect: 5,
    correct_attempts: 120, incorrect_attempts: 5, elapsed_ms: 30000,
  });
  assert.equal(stats.wpm, 48);
  assert.equal(stats.raw_wpm, 50);
  assert.equal(stats.accuracy, 96);
});

test("a corrected mistake still affects accuracy and raw speed", () => {
  const stats = calculateStats({
    ...empty, final_correct: 7, correct_attempts: 7, incorrect_attempts: 1, elapsed_ms: 6000,
  });
  assert.equal(stats.total_attempts, 8);
  assert.equal(stats.accuracy, 87.5);
  assert.equal(stats.wpm, 14);
  assert.equal(stats.raw_wpm, 16);
});

test("zero time and no attempts produce finite scores", () => {
  assert.equal(calculateStats(empty).accuracy, 0);
  const stats = calculateStats({ ...empty, final_correct: 1, correct_attempts: 1 });
  assert.equal(stats.wpm, 0);
  assert.equal(stats.raw_wpm, 0);
});

test("rejects inconsistent counts and invalid time", () => {
  assert.throws(() => calculateStats({ ...empty, final_correct: 1 }), RangeError);
  assert.throws(() => calculateStats({ ...empty, elapsed_ms: -1 }), RangeError);
  assert.throws(() => calculateStats({ ...empty, elapsed_ms: "0" }), TypeError);
});
