import { createEngine } from "../../static/js/core/index.js";

// Reproduce a run without a browser, real clock or network connection.
export function replay(config, inputs, duration) {
  const engine = createEngine(config);
  for (const [index, key] of inputs.entries()) {
    const action = key === "Backspace" ? { type: "backspace" } : { type: "type", key };
    engine.dispatch(action, duration * index / Math.max(1, inputs.length - 1));
  }
  engine.dispatch({ type: "tick" }, duration);
  return engine.getResult();
}
