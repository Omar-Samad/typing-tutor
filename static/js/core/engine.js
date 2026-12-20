import { generatePractice } from "./practice.js";
import { calculateStats } from "./scoring.js";
import { passageWords, validateExpanded } from "./content-selection.js";

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

function validate({ result_id, activity, lesson_id, practice, parent_result_id, text, words, seed }) {
  if ((parent_result_id !== null && typeof parent_result_id !== "string") ||
      (lesson_id !== null && typeof lesson_id !== "number") ||
      typeof result_id !== "string" || typeof activity !== "string" ||
      typeof text !== "string" || !Array.isArray(words) || typeof seed !== "number") {
    throw new TypeError("Invalid engine configuration");
  }
  if (!uuid.test(result_id) || !Number.isInteger(seed) || seed < 0 || seed > 0xffffffff) {
    throw new RangeError("Invalid result ID or seed");
  }
  const lesson = activity === "lesson";
  const adaptive = activity === "adaptive";
  if ((!lesson && !adaptive && activity !== "practice") ||
      (lesson ? !Number.isInteger(lesson_id) || lesson_id < 1 || lesson_id > 120 : lesson_id !== null) ||
      (adaptive ? !uuid.test(parent_result_id) || parent_result_id === result_id : parent_result_id !== null)) {
    throw new RangeError("Activity and IDs do not match");
  }
  if (activity === "practice") {
    if (!practice || typeof practice !== "object" || Array.isArray(practice)) {
      throw new TypeError("Expected a practice settings object");
    }
    if (Object.hasOwn(practice, "content_type")) validateExpanded(practice, text, words);
    else if (text !== "") throw new RangeError("Practice requires generated text");
  } else if (practice !== null || words.length || !/^[ -~]+$/.test(text)) {
    throw new RangeError("Expected a printable fixed exercise");
  }
}

export function createEngine(config) {
  validate(config);
  const { result_id, activity, lesson_id, parent_result_id } = config;
  const practice = config.practice && Object.freeze({ ...config.practice });
  const duration = practice?.mode === "time" ? practice.amount * 1000 : null;
  let { text, seed } = config;
  const authored = Boolean(practice?.content_type && practice.content_type !== "words");
  const localOnly = authored && practice.mode === "words";
  const source = text;
  if (localOnly) text = passageWords([source], practice.amount);
  let words = [...config.words];
  let typed = "";
  let status = "ready";
  let start = null;
  let last = -Infinity;
  let elapsed_ms = 0;
  let result = null;
  let remainingWords = 0;
  const keys = new Map();
  const counts = { final_correct: 0, final_incorrect: 0, correct_attempts: 0, incorrect_attempts: 0 };

  function appendChunk() {
    const { mode, amount, numbers, punctuation } = practice;
    const settings = practice.content_type ? { mode, amount, numbers, punctuation } : practice;
    const chunk = generatePractice(settings, words, seed);
    text += (text ? " " : "") + chunk.text;
    seed = chunk.seed;
    remainingWords += 50;
  }
  if (practice && !authored) appendChunk();

  function getState() {
    return Object.freeze({
      status, text, typed, cursor: typed.length, elapsed_ms,
      expected_key: status === "ready" || status === "running" ? text[typed.length] : null,
      remaining_ms: duration === null ? null : duration - elapsed_ms,
      stats: Object.freeze(calculateStats({ ...counts, elapsed_ms })),
    });
  }

  function finish() {
    status = "completed";
    if (!typed.length) return;
    elapsed_ms = Math.max(1, elapsed_ms);
    const stats = calculateStats({ ...counts, elapsed_ms });
    const rows = [...keys.keys()].sort().map(key => Object.freeze({ key, ...keys.get(key) }));
    result = Object.freeze({
      result_id, activity, lesson_id, practice, parent_result_id, elapsed_ms,
      target_length: typed.length, ...stats,
      passed: activity === "lesson" ? stats.correct_attempts * 10 >= stats.total_attempts * 9 : null,
      keys: Object.freeze(rows),
    });
  }

  function type(key) {
    const expected = text[typed.length];
    const correct = key === expected;
    const row = keys.get(expected) ?? { correct: 0, incorrect: 0 };
    row[correct ? "correct" : "incorrect"]++;
    keys.set(expected, row);
    counts[correct ? "correct_attempts" : "incorrect_attempts"]++;
    counts[correct ? "final_correct" : "final_incorrect"]++;
    typed += key;
    if (duration !== null) {
      if (authored) {
        if (text.length - typed.length < 40) text += " " + source;
      } else if (expected === " " && --remainingWords < 10) appendChunk();
    } else if (typed.length === text.length) finish();
  }

  function backspace() {
    if (!typed.length) return;
    const expected = text[typed.length - 1];
    counts[typed.at(-1) === expected ? "final_correct" : "final_incorrect"]--;
    if (duration !== null && !authored && expected === " ") remainingWords++;
    typed = typed.slice(0, -1);
  }

  function dispatch(action, now_ms) {
    if (status === "disposed") throw new Error("Engine disposed");
    if (status === "completed" || status === "cancelled") return getState();
    if (!Number.isFinite(now_ms)) throw new TypeError("Expected a finite timestamp");
    if (now_ms < last) throw new RangeError("Clock moved backwards");
    last = now_ms;
    if (start !== null) {
      elapsed_ms = Math.floor(now_ms - start);
      // The deadline takes priority over a simultaneous keystroke or cancellation.
      if (duration !== null && now_ms >= start + duration) {
        elapsed_ms = duration;
        finish();
        return getState();
      }
    }
    if (action.type === "cancel") status = "cancelled";
    else if (action.type === "backspace") backspace();
    else if (action.type === "type" && typeof action.key === "string" && /^[ -~]$/.test(action.key)) {
      if (start === null) {
        start = now_ms;
        status = "running";
      }
      type(action.key);
    }
    return getState();
  }

  function dispose() {
    status = "disposed";
    keys.clear();
    words = [];
    text = typed = "";
    result = null;
  }

  return {
    getState, dispatch, dispose,
    getResult: () => localOnly ? null : result,
    getLocalResult: () => result,
  };
}
