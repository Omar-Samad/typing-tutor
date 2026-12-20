"""Private account reports and category-specific local rankings."""

import re

from flask import Blueprint, request, session

from .auth import api, error
from .database import get_db
from .lessons import progress_data
from .results import summary

routes = Blueprint("reports", __name__)
api.register_blueprint(routes)


@routes.get("/dashboard")
def dashboard():
    user_id = session["user_id"]
    data = progress_data(user_id)
    del data["completed_ids"]
    data["practice_count"] = get_db().execute(
        "SELECT count(*) FROM attempts WHERE user_id = ? AND activity = 'practice'",
        (user_id,),
    ).fetchone()[0]
    return {"data": data}


@routes.get("/keys")
def key_statistics():
    rows = get_db().execute(
        """SELECT expected_key AS key, SUM(correct) AS correct, SUM(incorrect) AS incorrect
           FROM attempts JOIN attempt_keys ON attempts.id = attempt_keys.attempt_id
           WHERE user_id = ? GROUP BY expected_key ORDER BY expected_key""",
        (session["user_id"],),
    )
    keys = [
        {**row, "accuracy": 100 * row["correct"] / (row["correct"] + row["incorrect"])}
        for row in rows
    ]
    return {"data": {"keys": keys}}


@routes.get("/history")
def history():
    params = {"limit": 20, "offset": 0}
    for field, values in request.args.lists():
        if (field not in params or len(values) != 1
                or not re.fullmatch(r"0|[1-9][0-9]{0,6}", values[0])):
            return error(422, "invalid_field", "Invalid history parameters.")
        params[field] = int(values[0])
    limit, offset = params["limit"], params["offset"]
    if not 1 <= limit <= 100 or offset > 1_000_000:
        return error(422, "invalid_field", "History range is out of bounds.")
    rows = get_db().execute(
        """SELECT * FROM attempts WHERE user_id = ?
           ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?""",
        (session["user_id"], limit + 1, offset),
    ).fetchall()
    next_offset = offset + limit if len(rows) > limit and offset + limit <= 1_000_000 else None
    return {"data": {"items": [summary(row) for row in rows[:limit]], "next_offset": next_offset}}


# Only fixed SQL fragments are interpolated. All request values are bound.
RANK_ORDER = """12000.0 * final_correct / elapsed_ms DESC,
                100.0 * correct_attempts / (correct_attempts + incorrect_attempts) DESC,
                created_at, id"""
QUALIFIED = """activity = 'practice'
               AND correct_attempts * 10 >= (correct_attempts + incorrect_attempts) * 9"""


@routes.get("/bests")
def bests():
    rows = get_db().execute(
        f"""WITH ranked AS (
               SELECT *, ROW_NUMBER() OVER (
                   PARTITION BY mode, amount, numbers, punctuation
                   ORDER BY {RANK_ORDER}
               ) AS position
               FROM attempts WHERE user_id = ? AND {QUALIFIED}
           )
           SELECT * FROM ranked WHERE position = 1
           ORDER BY mode, amount, numbers, punctuation""",
        (session["user_id"],),
    )
    return {"data": {"items": [summary(row) for row in rows]}}


@routes.get("/leaderboard")
def leaderboard():
    args = request.args
    fields = {"mode", "amount", "numbers", "punctuation"}
    if set(args) != fields or any(len(args.getlist(k)) != 1 for k in fields):
        return error(422, "invalid_field", "Supply each practice setting exactly once.")
    mode = args["mode"]
    bounds = {"time": (5, 3600), "words": (1, 1000)}
    if mode not in bounds:
        return error(422, "invalid_field", "Choose time or words.", "mode")
    low, high = bounds[mode]
    if not re.fullmatch(r"[1-9][0-9]{0,3}", args["amount"]) or not low <= int(args["amount"]) <= high:
        return error(422, "invalid_field", f"Enter a whole number from {low} to {high}.", "amount")
    for flag in ("numbers", "punctuation"):
        if args[flag] not in ("true", "false"):
            return error(422, "invalid_field", "Use true or false.", flag)
    rows = get_db().execute(
        f"""WITH ranked AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY user_id ORDER BY {RANK_ORDER}
                ) AS position
                FROM attempts WHERE {QUALIFIED}
                  AND mode = ? AND amount = ? AND numbers = ? AND punctuation = ?
            ), winners AS (
                SELECT * FROM ranked WHERE position = 1
                ORDER BY {RANK_ORDER} LIMIT 20
            )
            SELECT username, 12000.0 * final_correct / elapsed_ms AS wpm,
                   100.0 * correct_attempts / (correct_attempts + incorrect_attempts) AS accuracy
            FROM winners JOIN users ON users.id = winners.user_id
            ORDER BY wpm DESC, accuracy DESC, winners.created_at, winners.id""",
        (mode, int(args["amount"]), args["numbers"] == "true", args["punctuation"] == "true"),
    )
    return {"data": {"items": [dict(row, rank=i) for i, row in enumerate(rows, 1)]}}
