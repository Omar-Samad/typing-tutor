"""Private account reports and category-specific local rankings."""

import re

from flask import Blueprint, request, session

from .auth import api, error
from .database import get_db
from .lessons import progress_data
from .results import summary
from .practice_config import FIELDS, filter_sql, leaderboard_filters, parse_filters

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
    args = request.args.copy()
    for field in params:
        if field not in args:
            continue
        values = args.poplist(field)
        if (len(values) != 1
                or not re.fullmatch(r"0|[1-9][0-9]{0,6}", values[0])):
            return error(422, "invalid_field", "Invalid history parameters.")
        params[field] = int(values[0])
    limit, offset = params["limit"], params["offset"]
    if not 1 <= limit <= 100 or offset > 1_000_000:
        return error(422, "invalid_field", "History range is out of bounds.")
    where, values = "", []
    if args:
        try:
            clause, values = filter_sql(parse_filters(args))
        except ValueError:
            return error(422, "invalid_field", "Check the practice filters.")
        where = " AND activity = 'practice' AND " + clause
    rows = get_db().execute(
        f"""SELECT * FROM attempts WHERE user_id = ?{where}
           ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?""",
        (session["user_id"], *values, limit + 1, offset),
    ).fetchall()
    next_offset = offset + limit if len(rows) > limit and offset + limit <= 1_000_000 else None
    return {"data": {"items": [summary(row) for row in rows[:limit]], "next_offset": next_offset}}


# Only fixed SQL fragments are interpolated. All request values are bound.
CATEGORY = ", ".join(FIELDS)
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
                   PARTITION BY {CATEGORY}
                   ORDER BY {RANK_ORDER}
               ) AS position
               FROM attempts WHERE user_id = ? AND {QUALIFIED}
           )
           SELECT * FROM ranked WHERE position = 1
           ORDER BY {CATEGORY}""",
        (session["user_id"],),
    )
    return {"data": {"items": [summary(row) for row in rows]}}


@routes.get("/leaderboard")
def leaderboard():
    try:
        clause, values = filter_sql(leaderboard_filters(request.args))
    except ValueError:
        return error(422, "invalid_field", "Supply one complete practice category.")
    rows = get_db().execute(
        f"""WITH ranked AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY user_id ORDER BY {RANK_ORDER}
                ) AS position
                FROM attempts WHERE {QUALIFIED}
                  AND {clause}
            ), winners AS (
                SELECT * FROM ranked WHERE position = 1
                ORDER BY {RANK_ORDER} LIMIT 20
            )
            SELECT username, 12000.0 * final_correct / elapsed_ms AS wpm,
                   100.0 * correct_attempts / (correct_attempts + incorrect_attempts) AS accuracy
            FROM winners JOIN users ON users.id = winners.user_id
            ORDER BY wpm DESC, accuracy DESC, winners.created_at, winners.id""",
        values,
    )
    return {"data": {"items": [dict(row, rank=i) for i, row in enumerate(rows, 1)]}}
