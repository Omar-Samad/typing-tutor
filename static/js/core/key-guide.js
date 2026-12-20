// US QWERTY base keys grouped by the finger that strikes them.
const fingers = {
  left_pinky: "`1qaz",
  left_ring: "2wsx",
  left_middle: "3edc",
  left_index: "45rtfgvb",
  right_index: "67yuhjnm",
  right_middle: "8ik,",
  right_ring: "9ol.",
  right_pinky: "0-=p[]\\;'/",
};

const symbols = {
  "`": ["Backquote", "~"],
  "-": ["Minus", "_"],
  "=": ["Equal", "+"],
  "[": ["BracketLeft", "{"],
  "]": ["BracketRight", "}"],
  "\\": ["Backslash", "|"],
  ";": ["Semicolon", ":"],
  "'": ["Quote", '"'],
  ",": ["Comma", "<"],
  ".": ["Period", ">"],
  "/": ["Slash", "?"],
};

const guides = new Map();
guides.set(" ", { code: "Space", finger: "thumb", shift_code: null });
for (const [finger, keys] of Object.entries(fingers)) {
  const oppositeShift = finger.startsWith("left_") ? "ShiftRight" : "ShiftLeft";
  for (const key of keys) {
    const [code, shifted] = symbols[key] ?? (/[0-9]/.test(key)
      ? ["Digit" + key, ")!@#$%^&*("[key]]
      : ["Key" + key.toUpperCase(), key.toUpperCase()]);
    guides.set(key, { code, finger, shift_code: null });
    guides.set(shifted, { code, finger, shift_code: oppositeShift });
  }
}

export function keyGuide(key) {
  if (typeof key !== "string") throw new TypeError("Expected a character");
  if (!guides.has(key)) throw new RangeError("Expected one printable ASCII character");
  return { ...guides.get(key) };
}
