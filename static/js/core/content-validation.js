// Legacy draft arrays are retained for callers using the original fixtures.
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
  if (entries && Object.hasOwn(entries, "schema_version")) {
    return { records: validateCollection(type, entries), issues: [] };
  }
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

const limits = new Map([
  ["words", [/^word-\d{4}$/, 20]],
  ["sentences", [/^sentence-\d{4}$/, 500]],
  ["paragraphs", [/^paragraph-\d{3}$/, 2500]],
  ["stories", [/^story-\d{3}$/, 12000]],
]);

export function validContentId(type, id) {
  return typeof id === "string" && limits.get(type)?.[0].test(id) && !/-0+$/.test(id);
}

export function validText(type, text) {
  return limits.has(type) && printable(text) && text.length <= limits.get(type)[1] &&
    !text.includes("  ") && (type !== "words" || /^[a-z]+$/.test(text));
}

export function validLevel(value) {
  return difficulties.has(value);
}

// The published format is strict. Never silently shorten a revisioned word pool.
export function validateCollection(type, data) {
  if (!limits.has(type) || data?.schema_version !== 1 || data.content_type !== type ||
      Object.keys(data).length !== 3 || !Array.isArray(data.items) || !data.items.length) {
    throw new RangeError("Invalid practice collection header");
  }
  const ids = new Set();
  const texts = new Set();
  const records = [];
  for (const [index, item] of data.items.entries()) {
    const authored = type !== "words";
    if (!item || Object.keys(item).length !== (authored ? 5 : 3) ||
        !validContentId(type, item.id) || !validLevel(item.difficulty) ||
        !validText(type, item.text) || ids.has(item.id) || texts.has(item.text) ||
        (authored && (typeof item.title !== "string" || !item.title.trim() ||
          item.title.trim() !== item.title || [...item.title].length > 100 ||
          /[\p{C}\p{Zl}\p{Zp}]/u.test(item.title) ||
          typeof item.category !== "string" || !/^[a-z0-9_]{1,50}$/.test(item.category)))) {
      throw new RangeError("Invalid or duplicate " + type + " record at index " + index);
    }
    ids.add(item.id);
    texts.add(item.text);
    records.push(Object.freeze({ ...item }));
  }
  return Object.freeze(records);
}
