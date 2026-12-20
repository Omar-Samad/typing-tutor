import assert from "node:assert/strict";
import test from "node:test";
import { detectWeakKeys } from "../../static/js/core/index.js";

const counts = (key, correct, incorrect) => ({ key, correct, incorrect });

test("requires five attempts and accuracy strictly below 90%", () => {
  assert.deepEqual(detectWeakKeys([
    counts("f", 9, 1), counts("j", 0, 4), counts("k", 4, 1),
  ]), ["k"]);
  assert.deepEqual(detectWeakKeys([]), []);
});

test("ranks by accuracy, errors and ASCII, keeping only three keys", () => {
  const keys = Object.freeze([
    counts("z", 4, 1), counts(" ", 4, 1), counts("a", 8, 2), counts("b", 3, 2),
  ]);
  assert.deepEqual(detectWeakKeys(keys), ["b", "a", " "]);
});

test("uses unrounded accuracy near the threshold", () => {
  assert.deepEqual(detectWeakKeys([counts("f", 2699, 301)]), ["f"]);
});

test("rejects duplicate keys, invalid characters and negative counts", () => {
  const row = counts("a", 3, 2);
  assert.throws(() => detectWeakKeys([row, row]), RangeError);
  assert.throws(() => detectWeakKeys([counts("Tab", 3, 2)]), RangeError);
  assert.throws(() => detectWeakKeys([counts("a", -1, 6)]), RangeError);
});
