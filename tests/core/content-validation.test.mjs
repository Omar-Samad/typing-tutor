import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { validatePracticeContent as validate } from "../../static/js/core/content-validation.js";

const samples = JSON.parse(readFileSync(new URL("./fixtures/practice.json", import.meta.url), "utf8"));

test("accepts all four synthetic collections without changing the text or order", () => {
  for (const [type, entries] of Object.entries(samples)) {
    assert.deepEqual(validate(type, entries), { records: entries, issues: [] });
  }
});

test("rejects unknown types and missing collections, and returns no candidates for empty input", () => {
  assert.throws(() => validate("articles", []), RangeError);
  for (const value of [null, undefined, {}, "words"]) {
    assert.throws(() => validate("words", value), TypeError);
  }
  assert.deepEqual(validate("words", []).records, []);
});

test("reports original positions and retains valid entries from a mixed collection", () => {
  const [valid] = samples.sentences;
  const result = validate("sentences", [
    null, valid, { ...valid, id: "s2", difficulty: "expert" },
    { ...valid, id: "" }, { ...valid, id: "s3", extra: true }, { id: "s4", difficulty: "easy" },
  ]);
  assert.deepEqual(result.records, [valid]);
  assert.deepEqual(result.issues, [
    { index: 0, reason: "record" }, { index: 2, reason: "difficulty" },
    { index: 3, reason: "id" }, { index: 4, reason: "unexpected_field" },
    { index: 5, reason: "text" },
  ]);
});

test("rejects conflicting IDs even if one entry is malformed", () => {
  const [word] = samples.words;
  assert.throws(() => validate("words", [word, { ...word, text: "" }]), /Duplicate content ID/);
});

test("keeps unique lowercase English words within the existing length limit", () => {
  const [word] = samples.words;
  for (const text of ["two words", "x".repeat(21), "A", "5", "can't", 12]) {
    assert.equal(validate("words", [{ ...word, text }]).records.length, 0);
  }
  const result = validate("words", [word, { ...word, id: "w2" }]);
  assert.deepEqual(result.records, [word]);
  assert.equal(result.issues[0].reason, "duplicate_word");
});

test("rejects untypeable passages without silently rewriting them", () => {
  for (const text of ["", "   ", " a", "b ", "a\nb", "a\tb", "don’t", null]) {
    assert.equal(validate("paragraphs", [{ ...samples.paragraphs[0], text }]).records.length, 0);
  }
});

test("requires a story title and a complete ordered list of printable paragraphs", () => {
  const [story] = samples.stories;
  for (const paragraphs of [[], ["ok", ""], "one", new Array(1), [undefined]]) {
    assert.equal(validate("stories", [{ ...story, paragraphs }]).records.length, 0);
  }
  assert.equal(validate("stories", [{ ...story, title: " " }]).records.length, 0);
  const source = structuredClone(story);
  const { records } = validate("stories", [source]);
  source.paragraphs.reverse();
  assert.deepEqual(records[0], story);
  assert.throws(() => records[0].paragraphs.reverse(), TypeError);
});
