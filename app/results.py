"""Atomic, account-scoped submission of finished typing results."""

from flask import Blueprint, current_app, g, session

from .auth import api, error
from .database import transaction
from .lessons import completed_ids
from .practice_config import EXTRA, stored_config
from .practice_content import describe, unavailable, word_pool
from .result_validation import (InvalidResult, authored_counts_valid, practice_alphabet,
                                scores, validate_result)

routes = Blueprint("results", __name__)
api.register_blueprint(routes)

SUMMARY_FIELDS = ("result_id", "activity", "lesson_id", "parent_result_id", "elapsed_ms",
                  "final_correct", "final_incorrect", "correct_attempts", "incorrect_attempts")


def summary(row):
    return {
        **{field: row[field] for field in SUMMARY_FIELDS},
        **scores(row),
        "practice": stored_config(row),
        "passed": None if row["passed"] is None else bool(row["passed"]),
        "created_at": row["created_at"],
    }


def insert_attempt(db, user_id, data):
    config = data["practice"] or {}
    params = dict(data, user_id=user_id, mode=config.get("mode"), amount=config.get("amount"),
                  numbers=config.get("numbers"), punctuation=config.get("punctuation"))
    params.update({field: config.get(field) for field in EXTRA})
    cursor = db.execute(
        """INSERT INTO attempts (
            user_id, result_id, activity, parent_result_id, lesson_id, mode, amount, numbers, punctuation,
            content_type, difficulty, content_id, content_revision,
            elapsed_ms, target_length, final_correct, final_incorrect,
            correct_attempts, incorrect_attempts, passed
        ) VALUES (
            :user_id, :result_id, :activity, :parent_result_id, :lesson_id, :mode, :amount, :numbers, :punctuation,
            :content_type, :difficulty, :content_id, :content_revision,
            :elapsed_ms, :target_length, :final_correct, :final_incorrect,
            :correct_attempts, :incorrect_attempts, :passed
        )""", params)
    db.executemany(
        "INSERT INTO attempt_keys(attempt_id, expected_key, correct, incorrect) VALUES (?,?,?,?)",
        [(cursor.lastrowid, k["key"], k["correct"], k["incorrect"]) for k in data["keys"]],
    )
    return db.execute("SELECT * FROM attempts WHERE id = ?", (cursor.lastrowid,)).fetchone()


def matches(db, row, data):
    stored = summary(row)
    # Derived metrics were already validated against the submitted counters.
    fields = (*SUMMARY_FIELDS, "practice", "passed")
    if any(stored[field] != data[field] for field in fields):
        return False
    keys = db.execute(
        "SELECT expected_key AS key, correct, incorrect FROM attempt_keys "
        "WHERE attempt_id = ? ORDER BY expected_key", (row["id"],))
    return [dict(key) for key in keys] == data["keys"]


def adaptive_error(db, user_id, data, lessons):
    parent = db.execute(
        "SELECT * FROM attempts WHERE user_id = ? AND result_id = ?",
        (user_id, data["parent_result_id"]),
    ).fetchone()
    if parent is None:
        return error(404, "not_found", "Source result not found.")
    if parent["activity"] == "adaptive":
        return error(422, "invalid_result", "Select a lesson or practice result.", "parent_result_id")
    if parent["activity"] == "lesson":
        if lessons is None:
            return error(503, "storage_unavailable", "Lessons are temporarily unavailable.")
        allowed = lessons[parent["lesson_id"] - 1]["allowed_keys"]
    elif parent["content_id"] is not None:
        item = current_app.extensions["practice"].get(parent["content_type"], {}).get(parent["content_id"])
        if not item or describe(item)["content_revision"] != parent["content_revision"]:
            return error(409, "content_changed", "Choose a current source passage.")
        allowed = item["text"]
    else:
        allowed = practice_alphabet(parent)

    keys = {item["key"] for item in data["keys"]}
    if not keys.issubset(allowed):
        return error(422, "invalid_result", "Exercise includes unsupported keys.", "keys")
    candidates = db.execute(
        """SELECT expected_key FROM attempt_keys
           WHERE attempt_id = ? AND correct + incorrect >= 5
             AND correct * 10 < (correct + incorrect) * 9
           ORDER BY 1.0 * correct / (correct + incorrect), incorrect DESC, expected_key""",
        (parent["id"],),
    )
    targets = [row[0] for row in candidates if row[0] in allowed][:3]
    if not targets or not keys.issuperset(targets):
        return error(422, "invalid_result", "Exercise must target eligible weak keys.", "keys")
    return None


def content_error(data):
    config = data["practice"]
    if not config or "content_type" not in config:
        return None
    kind = config["content_type"]
    items = current_app.extensions["practice"].get(kind)
    if not items:
        return unavailable()
    if kind == "words":
        pool = word_pool(items, config["difficulty"])
        if not pool["words"]:
            return unavailable()
        digest = pool["content_revision"]
    else:
        item = items.get(config["content_id"])
        if not item:
            return error(404, "not_found", "Passage not found.")
        if item["difficulty"] != config["difficulty"]:
            return error(422, "invalid_result", "Difficulty mismatch.", "practice")
        digest = describe(item)["content_revision"]
    if digest != config["content_revision"]:
        return error(409, "content_changed", "Select the content again.")
    if kind != "words" and not authored_counts_valid(data, item["text"]):
        return error(422, "invalid_result", "Passage counters do not match.", "keys")
    return None


@routes.post("/results")
def save_result():
    data = g.body
    lessons = current_app.extensions["lessons"]
    if lessons is None and isinstance(data, dict) and data.get("activity") == "lesson":
        return error(503, "storage_unavailable", "Lessons are temporarily unavailable.")
    try:
        validate_result(data, lessons)
    except InvalidResult as exc:
        return error(422, "invalid_result", "Check the submitted typing result.", exc.args[0])

    user_id = session["user_id"]
    # BEGIN IMMEDIATE serializes competing retries before the lookup.
    with transaction() as db:
        row = db.execute(
            "SELECT * FROM attempts WHERE user_id = ? AND result_id = ?",
            (user_id, data["result_id"]),
        ).fetchone()
        created = row is None
        if created:
            if data["activity"] == "practice":
                failure = content_error(data)
                if failure is not None:
                    return failure
            if data["activity"] == "adaptive":
                failure = adaptive_error(db, user_id, data, lessons)
                if failure is not None:
                    return failure
            row = insert_attempt(db, user_id, data)
        elif not matches(db, row, data):
            return error(409, "result_conflict", "That result ID has already been used.")
        count = len(completed_ids(user_id))
    return {"data": {"result": summary(row), "completed_count": count}}, 201 if created else 200
