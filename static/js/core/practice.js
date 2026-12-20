import { createPicker } from "./random.js";

// data/words.json is an original selection of common English words.
// No external dictionary or third-party word list was used.
export function generatePractice(practice, words, seed) {
  const { mode, amount, numbers, punctuation } = practice;
  if (typeof mode !== "string" || typeof numbers !== "boolean" || typeof punctuation !== "boolean" ||
      typeof amount !== "number" || typeof seed !== "number" || !Array.isArray(words)) {
    throw new TypeError("Invalid practice settings, word list or seed");
  }
  const fields = ["mode", "amount", "numbers", "punctuation"];
  if (Object.keys(practice).some(field => !fields.includes(field))) {
    throw new RangeError("Unexpected practice setting");
  }
  if (mode !== "time" && mode !== "words") throw new RangeError("Unknown practice mode");
  const [min, max] = mode === "time" ? [5, 3600] : [1, 1000];
  if (!Number.isInteger(amount) || amount < min || amount > max) {
    throw new RangeError("Practice amount out of range");
  }
  const random = createPicker(seed);
  const unique = new Set(words);
  if (!words.length || unique.size !== words.length || unique.has(undefined) ||
      words.some(word => typeof word !== "string" || !/^[a-z]{1,20}$/.test(word))) {
    throw new RangeError("Expected unique lowercase words of 1 to 20 letters");
  }

  const count = mode === "time" ? 50 : amount;
  const tokens = [];
  for (let i = 1; i <= count; i++) {
    const numeric = numbers && (i % 5 === 0 || (count < 5 && i === count));
    let token = numeric ? String(random.index(10000)) : words[random.index(words.length)];
    if (punctuation && i % 10 === 1) {
      token = token[0].toUpperCase() + token.slice(1);
    }
    if (punctuation && (i % 10 === 0 || i === count)) token += ".";
    tokens.push(token);
  }
  return { text: tokens.join(" "), seed: random.seed };
}
