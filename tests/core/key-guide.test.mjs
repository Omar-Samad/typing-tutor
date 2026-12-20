import assert from "node:assert/strict";
import test from "node:test";
import { keyGuide } from "../../static/js/core/index.js";

test("home keys and space use the correct fingers", () => {
  assert.deepEqual(keyGuide("f"), { code: "KeyF", finger: "left_index", shift_code: null });
  assert.deepEqual(keyGuide("J"), { code: "KeyJ", finger: "right_index", shift_code: "ShiftLeft" });
  assert.deepEqual(keyGuide(" "), { code: "Space", finger: "thumb", shift_code: null });
});

test("every printable US character maps to a unique key and Shift combination", () => {
  const combinations = new Set();
  for (let n = 32; n <= 126; n++) {
    const { code, shift_code } = keyGuide(String.fromCharCode(n));
    combinations.add(code + ":" + shift_code);
  }
  assert.equal(combinations.size, 95);
});

test("letters and symbols use the same physical key with opposite-hand Shift", () => {
  const base = "`1234567890-=" + "qwertyuiop[]\\" + "asdfghjkl;'" + "zxcvbnm,./";
  const shifted = "~!@#$%^&*()_+" + "QWERTYUIOP{}|" + 'ASDFGHJKL:"' + "ZXCVBNM<>?";
  for (const [i, key] of [...base].entries()) {
    const guide = keyGuide(key);
    assert.equal(guide.shift_code, null);
    const shift_code = "`12345qwertasdfgzxcvb".includes(key) ? "ShiftRight" : "ShiftLeft";
    assert.deepEqual(keyGuide(shifted[i]), { ...guide, shift_code });
  }
});

test("rejects unsupported input", () => {
  for (const key of ["", "Enter", "\n", "é"]) assert.throws(() => keyGuide(key), RangeError);
  assert.throws(() => keyGuide(null), TypeError);
});
