import { detectWeakKeys } from "./weak-keys.js";

export function generateAdaptiveExercise({ result, allowed_keys, words, seed }) {
  if (!result || !["lesson", "practice"].includes(result.activity)) return null;
  if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff) {
    throw new RangeError("Expected an unsigned 32-bit seed");
  }
  const allowed = new Set(allowed_keys);
  for (const key of allowed) {
    if (typeof key !== "string" || !/^[ -~]$/.test(key)) throw new RangeError("Invalid key");
    if (result.activity === "practice" && !(
      /^[a-z ]$/.test(key) ||
      (result.practice.numbers && /^[0-9]$/.test(key)) ||
      (result.practice.punctuation && /^[A-Z.]$/.test(key))
    )) allowed.delete(key);
  }

  const targets = detectWeakKeys(result.keys.filter(row => allowed.has(row.key)));
  const letters = [...allowed].filter(key => key !== " ");
  if (!targets.length || !letters.length) return null;

  const limit = Math.max(10, Math.min(60, Math.ceil(result.target_length / 2)));
  const pool = words.filter(word => /^[a-z]{1,20}$/.test(word) &&
    [...word].every(key => allowed.has(key)));
  function pick(items) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return items[Math.floor(seed / 2 ** 32 * items.length)];
  }

  // Give every target a turn before filling remaining space with longer words.
  let text = "";
  for (let round = 0; text.length < limit; round++) {
    const target = targets[round % targets.length];
    if (target === " ") {
      if (!text) text = pick(letters);
      if (limit - text.length >= 2) text += " ";
      text += pick(letters);
      continue;
    }
    const separator = text && allowed.has(" ") && !targets.includes(" ") &&
      limit - text.length >= 2 ? " " : "";
    text += separator;
    const remaining = limit - text.length;
    const candidates = pool.filter(word => word.includes(target) && word.length <= remaining);
    if (round >= targets.length && candidates.length) {
      text += pick(candidates);
    } else {
      text += target;
      if (remaining >= 2 && !targets.includes(" ")) text += pick(letters);
    }
  }
  return { text, targets };
}
