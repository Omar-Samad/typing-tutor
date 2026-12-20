import { validLevel, validText, validContentId, validateCollection } from "./content-validation.js";
import { createPicker } from "./random.js";

export function selectContent(collection, { difficulty = "medium", seed, previousId } = {}) {
  const type = collection?.content_type;
  const records = validateCollection(type, collection);
  if (!validLevel(difficulty)) throw new RangeError("Invalid difficulty");
  const pool = records.filter(row => row.difficulty === difficulty);
  if (!pool.length) throw new RangeError("No content for this difficulty");
  if (type === "words") return pool.map(row => row.text);
  const choices = pool.length > 1 ? pool.filter(row => row.id !== previousId) : pool;
  return choices[createPicker(seed).index(choices.length)];
}

// Cut only at token boundaries. Continue in the supplied order, wrapping as needed.
export function passageWords(passages, amount) {
  if (!Number.isInteger(amount) || amount < 1 || amount > 1000 ||
      !Array.isArray(passages) || !passages.length) throw new RangeError("Invalid word exercise");
  const tokens = [];
  for (let i = 0; tokens.length < amount; i++) {
    const text = passages[i % passages.length];
    if (!validText("stories", text)) throw new RangeError("Invalid passage text");
    tokens.push(...text.split(" ", amount - tokens.length));
  }
  return tokens.join(" ");
}

export function validateExpanded(p, text, words) {
  const fields = ["mode", "amount", "numbers", "punctuation", "content_type",
    "difficulty", "content_id", "content_revision"];
  if (Object.keys(p).length !== fields.length || fields.some(k => !Object.hasOwn(p, k)) ||
      !validLevel(p.difficulty) || typeof p.content_revision !== "string" ||
      !/^[a-f0-9]{64}$/.test(p.content_revision)) throw new RangeError("Invalid practice metadata");
  if (p.content_type === "words") {
    if (p.content_id !== null || text !== "" || !["time", "words"].includes(p.mode)) {
      throw new RangeError("Invalid word pool or mode");
    }
    return;
  }
  if (!validContentId(p.content_type, p.content_id) || !validText(p.content_type, text) ||
      words.length || p.numbers !== null || p.punctuation !== null) {
    throw new RangeError("Invalid authored passage");
  }
  const { mode, amount } = p;
  if (mode === "passage" && amount === null) return;
  if (mode === "time" && Number.isInteger(amount) && amount >= 5 && amount <= 3600) return;
  if (mode === "words" && Number.isInteger(amount) && amount >= 1 && amount <= 1000) return;
  throw new RangeError("Invalid authored practice mode or amount");
}
