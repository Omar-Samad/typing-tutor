// Replay synthetic inputs using the team's real engine, with a controlled clock.
import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const { createEngine, generateAdaptiveExercise, keyGuide } =
  await import(pathToFileURL(process.argv[2]));
const { lesson, words } = JSON.parse(readFileSync(0, "utf8"));
for (let code = 32; code <= 126; code++) {
  assert.ok(keyGuide(String.fromCharCode(code)).finger);
}

function run(options, errors = 0) {
  const engine = createEngine({
    result_id: randomUUID(), lesson_id: null, parent_result_id: null,
    practice: null, text: "", words: [], seed: 42, ...options,
  });
  let time = 0;
  for (const key of engine.getState().text) {
    if (errors > 0) {
      engine.dispatch({type: "type", key: "x"}, time);
      engine.dispatch({type: "backspace"}, time + 1);
      time += 2;
      errors--;
    }
    engine.dispatch({type: "type", key}, time);
    time += 100;
  }
  if (options.practice?.mode === "time") {
    engine.dispatch({type: "tick"}, Math.max(time, options.practice.amount * 1000 + 500));
  }
  const result = engine.getResult();
  assert.ok(result);
  engine.dispose();
  return result;
}

const exercise = {activity: "lesson", lesson_id: lesson.id, text: lesson.text};
const pass = run(exercise);
const fail = run(exercise, 2);
assert.ok(pass.passed && !fail.passed);
const generate = result => generateAdaptiveExercise({
  result, allowed_keys: lesson.allowed_keys, words, seed: 42,
});
assert.equal(generate(pass), null);
const drill = run({
  activity: "adaptive", parent_result_id: fail.result_id, text: generate(fail).text,
});
assert.equal(generate(drill), null);
const results = [pass, fail, drill];
for (const mode of ["time", "words"]) {
  for (const numbers of [false, true]) {
    for (const punctuation of [false, true]) {
      const practice = {mode, amount: mode === "time" ? 5 : 11, numbers, punctuation};
      results.push(run({activity: "practice", practice, words}));
    }
  }
}
process.stdout.write(JSON.stringify(results));
