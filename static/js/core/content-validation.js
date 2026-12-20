// Proposed offline practice records. Keep loading and selection outside this module.
const types = new Set(["words", "sentences", "paragraphs", "stories"]);
const difficulties = new Set(["easy", "medium", "hard"]);
const textFields = ["id", "difficulty", "text"];
const storyFields = ["id", "difficulty", "title", "paragraphs"];

function printable(value) {
  return typeof value === "string" && /^[ -~]+$/.test(value) && value.trim() === value;
}

function invalidField(type, record) {
  if (!record || typeof record !== "object" || Array.isArray(record)) return "record";
  const fields = type === "stories" ? storyFields : textFields;
  if (Object.keys(record).some(key => !fields.includes(key))) return "unexpected_field";
  const missing = fields.find(key => !Object.hasOwn(record, key));
  if (missing) return missing;
  if (!printable(record.id)) return "id";
  if (!difficulties.has(record.difficulty)) return "difficulty";
  if (type === "stories") {
    if (!printable(record.title)) return "title";
    if (!Array.isArray(record.paragraphs) || !record.paragraphs.length) return "paragraphs";
    for (const paragraph of record.paragraphs) {
      if (!printable(paragraph)) return "paragraphs";
    }
  } else {
    if (!printable(record.text)) return "text";
    if (type === "words" && !/^[a-z]{1,20}$/.test(record.text)) return "text";
  }
  return null;
}

/**
 * Validate one decoded collection before selecting a difficulty.
 * Words, sentences and paragraphs use {id, difficulty, text}. Stories use
 * {id, difficulty, title, paragraphs}, with one printable string per paragraph.
 * Unknown types, missing arrays and duplicate IDs reject the collection.
 * Other issues carry the zero-based source index. An empty records array
 * means practice is unavailable for this collection. Never substitute other text.
 */
export function validatePracticeContent(type, entries) {
  if (!types.has(type)) throw new RangeError("Unsupported practice content type");
  if (!Array.isArray(entries)) throw new TypeError("Expected a practice content array");

  const ids = new Set();
  const words = new Set();
  const records = [];
  const issues = [];
  for (const [index, entry] of entries.entries()) {
    if (printable(entry?.id)) {
      if (ids.has(entry.id)) throw new RangeError("Duplicate content ID at index " + index);
      ids.add(entry.id);
    }
    const field = invalidField(type, entry);
    if (field) {
      issues.push({ index, reason: field });
      continue;
    }
    if (type === "words") {
      if (words.has(entry.text)) {
        issues.push({ index, reason: "duplicate_word" });
        continue;
      }
      words.add(entry.text);
    }
    const copy = { ...entry };
    if (type === "stories") copy.paragraphs = Object.freeze([...entry.paragraphs]);
    records.push(Object.freeze(copy));
  }
  return { records: Object.freeze(records), issues };
}
