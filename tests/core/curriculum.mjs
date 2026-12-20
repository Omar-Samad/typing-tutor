import { createEngine, generateAdaptiveExercise, keyGuide } from "../../static/js/core/index.js";

// Run in Node or a browser. No lesson data is bundled with the engine.
export function checkCurriculum(lessons, words) {
  if (lessons.length !== 120) throw new Error("Expected 120 lessons");
  let taught = [];
  let drills = 0;
  const results = [];
  for (const [index, lesson] of lessons.entries()) {
    const { id, new_keys, allowed_keys, text } = lesson;
    function check(condition, message) {
      if (!condition) throw new Error("Lesson " + id + ": " + message);
    }
    check(id === index + 1 && lesson.order === id, "unexpected sequence");
    check(lesson.finger_map === "us_qwerty_v1" && lesson.min_accuracy === 90, "unexpected rules");
    taught = taught.concat(new_keys);
    check(new Set(taught).size === taught.length && taught.join("") === allowed_keys.join(""),
      "inconsistent key progression");
    for (const key of new_keys) {
      check(text.includes(key) && keyGuide(key).finger, "missing new key " + JSON.stringify(key));
    }
    const engine = createEngine({
      result_id: crypto.randomUUID(), activity: "lesson", lesson_id: id, practice: null,
      parent_result_id: null, text, words: [], seed: id,
    });
    let state = engine.getState();
    for (const key of text) {
      check(taught.includes(key) && state.expected_key === key, "unexpected key at " + state.cursor);
      state = engine.dispatch({ type: "type", key }, state.cursor * 100);
    }
    const result = engine.getResult();
    check(result?.passed && result.accuracy === 100 && result.final_correct === text.length,
      "perfect replay failed");
    results.push(result);
    engine.dispose();

    // Simulate one weak key at a time, including keys introduced in earlier lessons.
    for (const key of taught) {
      const drill = generateAdaptiveExercise({
        result: { activity: "lesson", target_length: text.length, keys: [{ key, correct: 3, incorrect: 2 }] },
        allowed_keys, words, seed: id,
      });
      check(drill?.text.includes(key) && [...drill.text].every(k => taught.includes(k)),
        "invalid drill for " + JSON.stringify(key));
      drills++;
    }
  }
  return { results, drills, keys: taught.length };
}
