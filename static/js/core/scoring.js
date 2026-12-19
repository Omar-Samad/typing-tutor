// Backspace changes the final text but never removes earlier attempts.
export function calculateStats({
  final_correct, final_incorrect, correct_attempts, incorrect_attempts, elapsed_ms,
}) {
  const counts = [final_correct, final_incorrect, correct_attempts, incorrect_attempts, elapsed_ms];
  if (counts.some(value => typeof value !== "number")) {
    throw new TypeError("Counts and elapsed milliseconds must be numbers");
  }
  const total_attempts = correct_attempts + incorrect_attempts;
  if (counts.some(value => !Number.isSafeInteger(value) || value < 0) ||
      !Number.isSafeInteger(total_attempts) ||
      final_correct > correct_attempts || final_incorrect > incorrect_attempts) {
    throw new RangeError("Invalid typing counts or duration");
  }

  // One standard word is five characters. Keep full precision for results.
  const speed = characters => elapsed_ms ? characters * 12000 / elapsed_ms : 0;
  return {
    final_correct, final_incorrect, correct_attempts, incorrect_attempts, total_attempts,
    wpm: speed(final_correct),
    raw_wpm: speed(total_attempts),
    accuracy: total_attempts ? 100 * correct_attempts / total_attempts : 0,
  };
}
