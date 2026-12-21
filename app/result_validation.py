"""Validate aggregate typing results without collecting raw keystrokes."""

import string
from collections import Counter
from uuid import UUID

from .practice_config import valid_config


FIELDS = set("result_id activity lesson_id practice parent_result_id elapsed_ms target_length "
             "final_correct final_incorrect correct_attempts incorrect_attempts total_attempts "
             "wpm raw_wpm accuracy passed keys".split())


class InvalidResult(ValueError):
    pass


def require(condition, field):
    if not condition:
        raise InvalidResult(field)


def integer(value, low=0, high=1_000_000):
    return type(value) is int and low <= value <= high


def scores(row):
    total = row["correct_attempts"] + row["incorrect_attempts"]
    return {
        "total_attempts": total,
        "wpm": row["final_correct"] * 12000 / row["elapsed_ms"],
        "raw_wpm": total * 12000 / row["elapsed_ms"],
        "accuracy": 100 * row["correct_attempts"] / total,
    }


def validate_keys(data):
    keys = data["keys"]
    require(isinstance(keys, list) and 1 <= len(keys) <= 95, "keys")
    counts = Counter()
    previous = ""
    correct = incorrect = 0
    for item in keys:
        require(isinstance(item, dict) and set(item) == {"key", "correct", "incorrect"}, "keys")
        key = item["key"]
        require(isinstance(key, str) and len(key) == 1 and " " <= key <= "~"
                and key > previous, "keys")
        previous = key
        require(integer(item["correct"]) and integer(item["incorrect"]), "keys")
        counts[key] = item["correct"] + item["incorrect"]
        require(counts[key] > 0, "keys")
        correct += item["correct"]
        incorrect += item["incorrect"]
    require(correct == data["correct_attempts"] and incorrect == data["incorrect_attempts"], "keys")
    return counts


def practice_alphabet(config):
    alphabet = string.ascii_lowercase + " "
    if config["numbers"]:
        alphabet += string.digits
    if config["punctuation"]:
        alphabet += string.ascii_uppercase + "."
    return alphabet


def validate_practice(data, counts):
    require(data["lesson_id"] is None and data["passed"] is None, "activity")
    config = data["practice"]
    require(valid_config(config), "practice")
    if config.get("content_type", "words") != "words":
        if config["mode"] == "time":
            require(data["elapsed_ms"] == config["amount"] * 1000, "elapsed_ms")
        return
    require(set(counts) <= set(practice_alphabet(config)), "keys")
    amount = config["amount"]
    if config["mode"] == "time":
        require(integer(amount, 5, 3600), "practice")
        require(data["elapsed_ms"] == amount * 1000, "elapsed_ms")
    else:
        require(config["mode"] == "words" and integer(amount, 1, 1000), "practice")
        periods = (amount + 9) // 10 if config["punctuation"] else 0
        numeric = max(1, amount // 5) if config["numbers"] else 0
        separators = amount - 1
        length = data["target_length"] - separators - periods
        require(amount <= length <= 20 * (amount - numeric) + 4 * numeric, "target_length")
        require(counts[" "] >= separators and counts["."] >= periods
                and sum(counts[k] for k in string.digits) >= numeric, "keys")


def validate_id(uid, field):
    require(isinstance(uid, str) and len(uid) == 36, field)
    try:
        parsed = UUID(uid)
    except ValueError:
        raise InvalidResult(field) from None
    require(str(parsed) == uid and parsed.version == 4, field)


def validate_result(data, lessons):
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise InvalidResult(None)
    validate_id(data["result_id"], "result_id")
    if data["activity"] == "adaptive":
        validate_id(data["parent_result_id"], "parent_result_id")
        require(data["parent_result_id"] != data["result_id"], "parent_result_id")
    else:
        require(data["parent_result_id"] is None, "parent_result_id")
    require(integer(data["elapsed_ms"], 1, 86_400_000), "elapsed_ms")
    for field in ("target_length", "total_attempts"):
        require(integer(data[field], 1), field)
    for outcome in ("correct", "incorrect"):
        final = data["final_" + outcome]
        attempts = data[outcome + "_attempts"]
        require(integer(final) and integer(attempts) and final <= attempts, "final_" + outcome)
    require(data["final_correct"] + data["final_incorrect"] == data["target_length"], "target_length")
    require(data["correct_attempts"] + data["incorrect_attempts"] == data["total_attempts"], "total_attempts")
    counts = validate_keys(data)
    if data["activity"] == "adaptive":
        require(all(data[k] is None for k in ("lesson_id", "practice", "passed")), "activity")
        require(10 <= data["target_length"] <= 60, "target_length")
    elif data["activity"] == "lesson":
        require(data["practice"] is None, "practice")
        require(integer(data["lesson_id"], 1, 120), "lesson_id")
        text = lessons[data["lesson_id"] - 1]["text"]
        require(data["target_length"] == len(text), "target_length")
        # Corrections can add attempts only for keys present in this lesson.
        expected = Counter(text)
        require(counts.keys() == expected.keys() and counts >= expected, "keys")
        passed = data["correct_attempts"] * 10 >= data["total_attempts"] * 9
        require(data["passed"] is passed, "passed")
    else:
        require(data["activity"] == "practice", "activity")
        validate_practice(data, counts)
    for field, expected in scores(data).items():
        value = data[field]
        require(type(value) in (int, float) and 0 <= value <= 12_000_000_000
                and abs(expected - value) <= 0.000001, field)


def authored_counts_valid(data, text):
    """Compare the final positions with the selected text, allowing corrections."""
    length = data["target_length"]
    config = data["practice"]
    if config["mode"] == "words":
        words = text.split(" ")
        copies, extra = divmod(config["amount"], len(words))
        text = " ".join(words * copies + words[:extra])
    if config["mode"] != "time":
        if length != len(text):
            return False
        expected = Counter(text)
    else:
        cycle = text + " "
        repetitions, remainder = divmod(length, len(cycle))
        expected = Counter(cycle[:remainder])
        if repetitions:
            expected.update({k: n * repetitions for k, n in Counter(cycle).items()})
    keys = data["keys"]
    attempts = Counter({r["key"]: r["correct"] + r["incorrect"] for r in keys})
    if not attempts >= expected:
        return False
    # Backspace can remove a suffix just before timeout. Its attempts remain
    # in history, but every position up to the furthest key must be reachable.
    extra = attempts.keys() - expected.keys()
    if extra:
        if data["practice"]["mode"] != "time":
            return False
        remaining = attempts - expected
        for char in cycle[remainder:]:
            if not remaining[char]:
                return False
            remaining[char] -= 1
            extra.discard(char)
            if not extra:
                break
        if extra:
            return False
    return all(sum(min(expected[r["key"]], r[outcome]) for r in keys) >= data["final_" + outcome]
               for outcome in ("correct", "incorrect"))
