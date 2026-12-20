"""Validate the permanent curriculum once and serve account-specific progress."""

import json
import string
from pathlib import Path

from flask import Blueprint, current_app, session

from .auth import api, error
from .database import get_db

routes = Blueprint("lessons", __name__)
api.register_blueprint(routes)

FIELDS = set("id order category title instructions new_keys allowed_keys text "
             "finger_map min_accuracy".split())
STAGES = (
    (25, "home", "asdfghjkl; "),
    (45, "upper", "qwertyuiop"),
    (60, "lower", "zxcvbnm"),
    (70, "alphabet", ""),
    (80, "capitals", string.ascii_uppercase),
    (90, "numbers", string.digits),
    (100, "punctuation", ".,'?!:-/\""),
    (105, "symbols", string.punctuation),
    (115, "sentences", ""),
    (120, "paragraphs", ""),
)


def validate_lessons(records):
    if not isinstance(records, list) or len(records) != 120:
        raise ValueError("Expected exactly 120 lessons")
    prefix = []
    for number, item in enumerate(records, 1):
        def require(condition, field):
            if not condition:
                raise ValueError(f"Lesson {number}: invalid {field}")

        end, category, introduced = next(stage for stage in STAGES if number <= stage[0])
        require(isinstance(item, dict) and item.keys() == FIELDS, "fields")
        for field in ("id", "order"):
            require(type(item[field]) is int and item[field] == number, field)
        require(item["category"] == category, "category")
        require(item["finger_map"] == "us_qwerty_v1", "finger_map")
        require(type(item["min_accuracy"]) is int and item["min_accuracy"] == 90, "min_accuracy")
        for field, limit in (("title", 80), ("instructions", 300)):
            value = item[field]
            require(isinstance(value, str) and value.strip() and len(value) <= limit, field)
        new = item["new_keys"]
        require(isinstance(new, list) and all(
            isinstance(key, str) and len(key) == 1 and key in introduced for key in new
        ), "new_keys")
        prefix.extend(new)
        require(len(prefix) == len(set(prefix)) and item["allowed_keys"] == prefix, "allowed_keys")
        if number == end and end <= 90:
            require(set(introduced) <= set(prefix), "stage coverage")
        text = item["text"]
        require(isinstance(text, str) and 1 <= len(text) <= (600 if number <= 105 else 1500)
                and text == text.strip() and set(new) <= set(text) <= set(prefix), "text")


def init_app(app):
    try:
        words = json.loads(Path(app.config["WORDS_PATH"]).read_text(encoding="utf-8"))
        if (not isinstance(words, list) or not words or not all(
                isinstance(word, str) and 1 <= len(word) <= 20 and word.isascii()
                and word.isalpha() and word.islower() for word in words)
                or len(set(words)) != len(words)):
            raise ValueError("Expected unique lowercase English words")
    except (OSError, ValueError, RecursionError) as exc:
        app.logger.info("Word list unavailable: %s", exc)
        words = None
    app.extensions["words"] = words
    try:
        records = json.loads(Path(app.config["LESSONS_PATH"]).read_text(encoding="utf-8"))
        validate_lessons(records)
    except (OSError, ValueError, RecursionError) as exc:
        app.logger.error("Curriculum unavailable: %s", exc)
        records = None
    app.extensions["lessons"] = records


@routes.get("/words")
def words():
    items = current_app.extensions["words"]
    if items is None:
        return error(503, "storage_unavailable", "Practice words are temporarily unavailable.")
    return {"data": {"words": items}}


def completed_ids(user_id):
    return {row[0] for row in get_db().execute(
        "SELECT DISTINCT lesson_id FROM attempts WHERE user_id = ? AND passed = 1",
        (user_id,),
    )}


def progress_data(user_id):
    completed = completed_ids(user_id)
    resume = next((n for n in range(1, 121) if n not in completed), None)
    return {"completed_ids": sorted(completed), "completed_count": len(completed),
            "total": 120, "resume_lesson_id": resume}


@routes.get("/progress")
def progress():
    return {"data": progress_data(session["user_id"])}


@routes.get("/lessons")
@routes.get("/lessons/<lesson_id>")
def lessons(lesson_id=None):
    records = current_app.extensions["lessons"]
    if records is None:
        return error(503, "storage_unavailable", "Lessons are temporarily unavailable.")
    if lesson_id is not None and not (
        1 <= len(lesson_id) <= 3 and lesson_id.isascii() and lesson_id.isdecimal()
        and not lesson_id.startswith("0") and int(lesson_id) <= len(records)
    ):
        return error(404, "not_found", "Lesson not found.")
    completed = completed_ids(session["user_id"])
    if lesson_id is not None:
        item = records[int(lesson_id) - 1]
        return {"data": {"lesson": item, "completed": item["id"] in completed}}
    return {"data": {"lessons": [
        {"id": item["id"], "category": item["category"], "title": item["title"],
         "completed": item["id"] in completed} for item in records
    ]}}
