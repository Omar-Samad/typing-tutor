// Use expected-key counts for one run, including mistakes fixed with Backspace.
export function detectWeakKeys(keys) {
  if (!Array.isArray(keys)) throw new TypeError("Expected an array of key counts");

  const seen = new Set();
  const weak = [];
  for (const { key, correct, incorrect } of keys) {
    if (typeof key !== "string" || !/^[ -~]$/.test(key) || seen.has(key)) {
      throw new RangeError("Each printable ASCII key must appear at most once");
    }
    seen.add(key);
    const total = correct + incorrect;
    if (![correct, incorrect, total].every(n => Number.isSafeInteger(n) && n >= 0)) {
      throw new RangeError("Expected nonnegative integer counts");
    }
    if (total >= 5 && correct * 10 < total * 9) {
      weak.push({ key, correct, incorrect, total });
    }
  }

  // Compare fractions before rounding, then prefer more errors and lower ASCII codes.
  weak.sort((a, b) =>
    a.correct * b.total - b.correct * a.total ||
    b.incorrect - a.incorrect ||
    a.key.charCodeAt(0) - b.key.charCodeAt(0)
  );
  return weak.slice(0, 3).map(entry => entry.key);
}
