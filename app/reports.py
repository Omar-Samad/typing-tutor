"""Private account reports derived from finished attempts."""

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


@routes.get("/bests")
def bests():
    rows = get_db().execute(
        """WITH ranked AS (
               SELECT *, ROW_NUMBER() OVER (
                   PARTITION BY mode, amount, numbers, punctuation
                   ORDER BY 12000.0 * final_correct / elapsed_ms DESC,
                            100.0 * correct_attempts / (correct_attempts + incorrect_attempts) DESC,
                            created_at, id
               ) AS position
               FROM attempts WHERE user_id = ? AND activity = 'practice'
                 AND correct_attempts * 10 >= (correct_attempts + incorrect_attempts) * 9
           )
           SELECT * FROM ranked WHERE position = 1
           ORDER BY mode, amount, numbers, punctuation""",
        (session["user_id"],),
    )
    return {"data": {"items": [summary(row) for row in rows]}}
