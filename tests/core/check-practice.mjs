import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { validateCollection, selectContent, createEngine } from "../../static/js/core/index.js";

const directory = process.argv[2] ?? "data/practice";
const sizes = { words: 5000, sentences: 1000, paragraphs: 300, stories: 150 };
for (const [kind, count] of Object.entries(sizes)) {
  const data = JSON.parse(readFileSync(join(directory, kind + ".json"), "utf8"));
  const records = validateCollection(kind, data);
  assert.equal(records.length, count);
  for (const difficulty of ["easy", "medium", "hard"]) {
    const selected = selectContent(data, { difficulty, seed: 42 });
    if (kind === "words") {
      assert.deepEqual(selected, records.filter(r => r.difficulty === difficulty).map(r => r.text));
    } else {
      assert.equal(selected.difficulty, difficulty);
      const next = selectContent(data, { difficulty, seed: 42, previousId: selected.id });
      assert.notEqual(next.id, selected.id);
    }
  }
  if (kind !== "words") {
    for (const row of records) {
      // Synthetic revision for local replay only. Never submit these results.
      const engine = createEngine({
        activity: "practice", lesson_id: null, parent_result_id: null, result_id: crypto.randomUUID(),
        words: [], text: row.text, seed: 0,
        practice: { mode: "passage", amount: null, numbers: null, punctuation: null,
          content_type: kind, content_id: row.id, difficulty: row.difficulty, content_revision: "0".repeat(64) },
      });
      let now = 0;
      for (const key of row.text) engine.dispatch({ type: "type", key }, now += 100);
      assert.equal(engine.getResult().accuracy, 100, row.id);
      assert.equal(engine.getResult().target_length, row.text.length);
      engine.dispose();
    }
  }
  console.log(kind, count, "passed");
}
