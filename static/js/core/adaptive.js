import { detectWeakKeys } from "./weak-keys.js";
import { createPicker } from "./random.js";

export function generateAdaptiveExercise({ result, allowed_keys, words, seed }) {
  if (!result || !["lesson", "practice"].includes(result.activity)) return null;
  const random = createPicker(seed);
  if (!Number.isSafeInteger(result.target_length) || result.target_length < 1) {
    throw new RangeError("Expected a positive source length");
  }
  const allowed = new Set(allowed_keys);
  for (const key of allowed) {
    if (typeof key !== "string" || !/^[ -~]$/.test(key)) throw new RangeError("Invalid key");
    if (result.activity === "practice" && result.practice.content_type &&
        result.practice.content_type !== "words") {
      // Expected characters observed in this run are a safe subset of the source.
      if (!result.keys.some(row => row.key === key)) allowed.delete(key);
    } else if (result.activity === "practice" && !(
      /^[a-z ]$/.test(key) ||
      (result.practice.numbers && /^[0-9]$/.test(key)) ||
      (result.practice.punctuation && /^[A-Z.]$/.test(key))
    )) allowed.delete(key);
  }

  const targets = detectWeakKeys(result.keys.filter(row => allowed.has(row.key)));
  const nonSpaces = [...allowed].filter(key => key !== " ");
  const letters = nonSpaces.filter(key => /^[a-zA-Z]$/.test(key));
  if (!targets.length || !nonSpaces.length) return null;
  const spacePartners = letters.length ? letters : nonSpaces;

  const limit = Math.max(10, Math.min(60, Math.ceil(result.target_length / 2)));
  const pool = words.filter(word => typeof word === "string" && /^[a-z]{1,20}$/.test(word) &&
    [...word].every(key => allowed.has(key)));
  const byTarget = new Map(targets.map(key => [key, pool.filter(word => word.includes(key))]));
  function pick(items) {
    return items[random.index(items.length)];
  }

  // Give every target a turn before filling remaining space with longer words.
  let text = "";
  for (let round = 0; text.length < limit; round++) {
    const target = targets[round % targets.length];
    if (target === " ") {
      if (!text) text = pick(spacePartners);
      if (limit - text.length >= 2) text += " ";
      text += pick(spacePartners);
      continue;
    }
    const separator = text && allowed.has(" ") && !targets.includes(" ") &&
      limit - text.length >= 2 ? " " : "";
    text += separator;
    const remaining = limit - text.length;
    const candidates = byTarget.get(target).filter(word => word.length <= remaining);
    if (round >= targets.length && candidates.length) {
      text += pick(candidates);
    } else {
      text += target;
      if (remaining >= 2 && !targets.includes(" ")) text += pick(nonSpaces);
    }
  }
  return { text, targets };
}
