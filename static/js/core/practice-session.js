import { createEngine } from "./engine.js";
import { createPicker } from "./random.js";

// The UI owns the animation frame. Capture session.current when binding callbacks.
export function createPracticeSession(config) {
  if (config.activity !== "practice") throw new RangeError("Expected practice");
  let options = { ...config, words: [...config.words], practice: { ...config.practice } };
  let current = createEngine(options);
  let initial = current.getState().text;

  function replace(next, requireChange) {
    if (!current) throw new Error("Session disposed");
    const candidate = createEngine(next);
    const text = candidate.getState().text;
    if (requireChange && text === initial) {
      candidate.dispose();
      return false;
    }
    current.dispose();
    current = candidate;
    options = next;
    initial = text;
    return true;
  }

  function restart() {
    return replace({ ...options, result_id: crypto.randomUUID() }, false);
  }

  function nextTest(items = []) {
    if (!current) throw new Error("Session disposed");
    const p = options.practice;
    const result_id = crypto.randomUUID();
    const random = createPicker(options.seed);
    if (!p.content_type || p.content_type === "words") {
      // The final two seeds put the first draw in opposite halves of any multiword pool.
      for (const seed of [random.index(2 ** 32), random.index(2 ** 32), 0, 1000]) {
        if (replace({ ...options, seed, result_id }, true)) return true;
      }
    } else {
      // Full API items from the current content type, including their server revisions.
      const choices = items.filter(item => item.difficulty === p.difficulty && item.id !== p.content_id);
      const start = random.index(choices.length);
      for (let i = 0; i < choices.length; i++) {
        const item = choices[(start + i) % choices.length];
        const practice = { ...p, content_id: item.id, content_revision: item.content_revision };
        if (replace({ ...options, practice, result_id, text: item.text, seed: random.seed }, true)) {
          return true;
        }
      }
    }
    return false;
  }

  return {
    get current() { return current; },
    getState: () => current.getState(),
    getResult: () => current?.getResult() ?? null,
    getLocalResult: () => current?.getLocalResult() ?? null,
    dispatch: (action, now, owner = current) =>
      current && owner === current ? current.dispatch(action, now) : null,
    restart, nextTest,
    dispose() {
      current?.dispose();
      current = options = initial = null;
    },
  };
}
