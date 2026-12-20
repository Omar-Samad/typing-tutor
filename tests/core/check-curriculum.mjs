import { readFileSync } from "node:fs";
import { checkCurriculum } from "./curriculum.mjs";

const read = path => JSON.parse(readFileSync(path, "utf8"));
const path = process.argv.slice(2).find(arg => arg !== "--json");
const lessons = read(path ?? new URL("../../data/lessons.json", import.meta.url));
const words = read(new URL("../../data/words.json", import.meta.url));
const { results, drills, keys } = checkCurriculum(lessons, words);
if (process.argv.includes("--json")) {
  process.stdout.write(JSON.stringify(results));
} else {
  console.log(`Passed ${results.length} lessons, ${keys} keys and ${drills} drill checks.`);
}
