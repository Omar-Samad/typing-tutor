import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { generatePractice } from "../../static/js/core/index.js";

const words = JSON.parse(readFileSync(new URL("../../data/words.json", import.meta.url)));
const defaults = { mode: "words", amount: 10, numbers: false, punctuation: false };
const run = (options, seed = 0) => generatePractice({ ...defaults, ...options }, words, seed);

test("fixed seed selects known words and restarts exactly", () => {
  assert.deepEqual(generatePractice({ ...defaults, amount: 2 }, ["a", "b", "c", "d"], 0),
    { text: "a b", seed: 1196435762 });
  assert.deepEqual(run({}, 42), run({}, 42));
  assert.match(run({ amount: 1000 }).text, /^[a-z]+( [a-z]+){999}$/);
});

test("timed practice continues in repeatable 50-word chunks", () => {
  const options = { mode: "time", amount: 30 };
  const first = run(options);
  const next = run(options, first.seed);
  assert.equal(first.text.split(" ").length, 50);
  assert.equal(next.text.split(" ").length, 50);
  assert.notEqual(first.text, next.text);
  assert.deepEqual(next, run(options, first.seed));
});

test("numbers and punctuation work independently and together", () => {
  assert.match(run({ numbers: true, amount: 1 }).text, /^\d{1,4}$/);
  assert.match(run({ numbers: true }).text, /^([a-z]+ ){4}\d{1,4}( [a-z]+){4} \d{1,4}$/);
  assert.match(run({ punctuation: true, amount: 2 }).text, /^[A-Z][a-z]* [a-z]+\.$/);
  const tokens = run({ numbers: true, punctuation: true, amount: 11 }).text.split(" ");
  assert.match(tokens[4], /^\d{1,4}$/);
  assert.match(tokens[9], /^\d{1,4}\.$/);
  assert.match(tokens[10], /^[A-Z][a-z]*\.$/);
});

test("rejects invalid settings, seeds and word pools", () => {
  for (const amount of [0, 1.5, 1001]) assert.throws(() => run({ amount }), RangeError);
  for (const amount of [4, 3601]) assert.throws(() => run({ mode: "time", amount }), RangeError);
  assert.throws(() => run({ numbers: "false" }), TypeError);
  assert.throws(() => run({}, 2 ** 32), RangeError);
  for (const pool of [[], ["A"], ["a", "a"], new Array(1)]) {
    assert.throws(() => generatePractice(defaults, pool, 0), RangeError);
  }
});

for (const numbers of [false, true]) {
  for (const punctuation of [false, true]) {
    test(`practice limits with numbers=${numbers}, punctuation=${punctuation}`, () => {
      for (const [mode, amount] of [["time", 5], ["time", 3600], ["words", 1], ["words", 1000]]) {
        const { text } = run({ mode, amount, numbers, punctuation }, 0xffffffff);
        const tokens = text.split(" ");
        assert.equal(tokens.length, mode === "time" ? 50 : amount);
        tokens.forEach((token, index) => {
          const period = punctuation && ((index + 1) % 10 === 0 || index === tokens.length - 1);
          assert.equal(token.endsWith("."), period);
          const body = period ? token.slice(0, -1) : token;
          if (numbers && (tokens.length === 1 || (index + 1) % 5 === 0)) {
            assert.match(body, /^[0-9]{1,4}$/);
          } else {
            assert.match(body, punctuation && index % 10 === 0 ? /^[A-Z][a-z]{0,19}$/ : /^[a-z]{1,20}$/);
          }
        });
      }
    });
  }
}
