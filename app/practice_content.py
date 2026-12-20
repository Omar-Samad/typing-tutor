"""Validate offline collections independently of the legacy word bank."""
import hashlib
import json
import re
from pathlib import Path

import click
from flask import current_app, request

from .auth import api, error

# Filename stem -> ID pattern, maximum text length, release count.
COLLECTIONS = {
    "words": (r"word-[0-9]{4}", 20, 5000),
    "sentences": (r"sentence-[0-9]{4}", 500, 1000),
    "paragraphs": (r"paragraph-[0-9]{3}", 2500, 300),
    "stories": (r"story-[0-9]{3}", 12000, 150),
}
LEVELS = ("easy", "medium", "hard")


def revision(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def valid_id(kind, value):
    return (isinstance(value, str) and re.fullmatch(COLLECTIONS[kind][0], value)
            and int(value.split("-")[1]) > 0)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return obj


def read_json(path):
    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("File too large")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def validate(kind, data):
    if (not isinstance(data, dict) or set(data) != {"schema_version", "content_type", "items"}
            or type(data["schema_version"]) is not int or data["schema_version"] != 1
            or data["content_type"] != kind or not isinstance(data["items"], list)
            or not data["items"]):
        raise ValueError("Invalid collection header")
    fields = {"id", "text", "difficulty"}
    if kind != "words":
        fields.update(("title", "category"))
    items, texts = {}, set()
    for i, item in enumerate(data["items"], 1):
        if (not isinstance(item, dict) or set(item) != fields
                or not all(isinstance(v, str) for v in item.values())):
            raise ValueError(f"Item {i}: invalid fields")
        key, text = item["id"], item["text"]
        if (not valid_id(kind, key) or key in items or text in texts
                or item["difficulty"] not in LEVELS):
            raise ValueError(f"Item {i}: invalid ID, difficulty or duplicate")
        if kind == "words":
            if not re.fullmatch("[a-z]{1,20}", text):
                raise ValueError(f"Item {i}: invalid word")
        else:
            title = item["title"]
            if (not 1 <= len(title) <= 100 or title.strip() != title or not title.isprintable()
                    or not re.fullmatch("[a-z0-9_]{1,50}", item["category"])
                    or not 1 <= len(text) <= COLLECTIONS[kind][1] or text.strip() != text
                    or "  " in text or not text.isascii() or not text.isprintable()):
                raise ValueError(f"Item {i}: invalid passage")
        texts.add(text)
        items[key] = item
    return items


def init_app(app):
    catalog = {}
    missing_words = False
    for kind in COLLECTIONS:
        path = Path(app.config["PRACTICE_DIR"]) / (kind + ".json")
        try:
            catalog[kind] = validate(kind, read_json(path))
        except FileNotFoundError:
            if kind == "words":
                missing_words = True
        except (OSError, ValueError, RecursionError) as exc:
            app.logger.warning("Unavailable %s: %s", path.name, exc)
    app.extensions["practice"] = catalog
    words = [item["text"] for item in catalog.get("words", {}).values()]
    if missing_words:
        try:
            legacy = read_json(Path(app.config["WORDS_PATH"]))
            if (isinstance(legacy, list) and all(isinstance(w, str) and re.fullmatch(
                    "[a-z]{1,20}", w) for w in legacy) and len(set(legacy)) == len(legacy)):
                words = legacy
        except (OSError, ValueError, RecursionError):
            app.logger.info("Legacy word bank unavailable")
    app.extensions["words"] = words or None

    @app.cli.command("check-practice")
    def check_practice():
        """Verify final collection sizes and difficulty coverage."""
        failures = []
        for kind, (_, _, expected) in COLLECTIONS.items():
            items = app.extensions["practice"].get(kind, {})
            missing = set(LEVELS) - {x["difficulty"] for x in items.values()}
            click.echo(f"{kind}: {len(items)}/{expected}")
            if missing or len(items) != expected:
                failures.append(kind)
        if failures:
            raise click.ClickException("Incomplete collections: " + ", ".join(failures))


def word_pool(items, difficulty):
    words = [i["text"] for i in items.values() if i["difficulty"] == difficulty]
    return {"words": words, "content_revision": revision("\n".join(words))}


def describe(item):
    return {**{k: v for k, v in item.items() if k != "text"},
            "character_count": len(item["text"]), "content_revision": revision(item["text"])}


def unavailable():
    return error(503, "storage_unavailable", "This practice collection is unavailable.")


@api.get("/practice/content")
def catalog():
    args = request.args
    kind = args.get("content_type")
    level = args.get("difficulty", "medium")
    fields = {"content_type", "difficulty"}
    if kind != "words":
        fields.update(("limit", "offset"))
    if (kind not in COLLECTIONS or level not in LEVELS or set(args) - fields
            or any(len(args.getlist(k)) != 1 for k in args)):
        return error(422, "invalid_field", "Invalid catalog filters.")
    limit, offset = args.get("limit", "20"), args.get("offset", "0")
    if (not re.fullmatch("[1-9][0-9]{0,2}", limit) or int(limit) > 100
            or not re.fullmatch("0|[1-9][0-9]{0,6}", offset) or int(offset) > 1_000_000):
        return error(422, "invalid_field", "Invalid page range.")
    items = current_app.extensions["practice"].get(kind)
    if not items:
        return unavailable()
    data = {"content_type": kind, "difficulty": level}
    if kind == "words":
        return {"data": data | word_pool(items, level)}
    rows = [item for item in items.values() if item["difficulty"] == level]
    start = int(offset)
    end = start + int(limit)
    data.update(items=[describe(item) for item in rows[start:end]],
                next_offset=end if end < len(rows) else None)
    return {"data": data}


@api.get("/practice/content/<content_id>")
def detail(content_id):
    for kind in COLLECTIONS:
        if kind == "words" or not valid_id(kind, content_id):
            continue
        items = current_app.extensions["practice"].get(kind)
        if items is None:
            return unavailable()
        item = items.get(content_id)
        if item:
            return {"data": {"content_type": kind, "item": item | describe(item)}}
    return error(404, "not_found", "Passage not found.")
