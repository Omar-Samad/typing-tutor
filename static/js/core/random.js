// Keep the same uint32 sequence for practice restarts and personalized drills.
export function createPicker(seed) {
  if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff) {
    throw new RangeError("Expected an unsigned 32-bit seed");
  }
  return {
    index(size) {
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
      return Math.floor(seed / 2 ** 32 * size);
    },
    get seed() { return seed; },
  };
}
