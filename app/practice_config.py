"""Shared practice category rules for JSON submissions and report queries."""
import re

from .practice_content import COLLECTIONS, LEVELS, valid_id

BASE = ("mode", "amount", "numbers", "punctuation")
EXTRA = ("content_type", "difficulty", "content_id", "content_revision")
FIELDS = BASE + EXTRA
BOUNDS = {"time": (5, 3600), "words": (1, 1000)}


def valid_config(config):
    if not isinstance(config, dict) or set(config) not in (set(BASE), set(FIELDS)):
        return False
    mode = config["mode"]
    if not isinstance(mode, str) or mode not in ("time", "words", "passage"):
        return False
    amount = config["amount"]
    if mode == "passage":
        if amount is not None:
            return False
    else:
        low, high = BOUNDS[mode]
        if type(amount) is not int or not low <= amount <= high:
            return False
    kind = config.get("content_type", "words")
    if "content_type" in config:
        digest = config["content_revision"]
        if (not isinstance(kind, str) or kind not in COLLECTIONS or config["difficulty"] not in LEVELS
                or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)):
            return False
    if kind == "words":
        return (mode != "passage" and config.get("content_id") is None
                and all(type(config[k]) is bool for k in ("numbers", "punctuation")))
    return (valid_id(kind, config["content_id"])
            and config["numbers"] is None and config["punctuation"] is None)


def stored_config(row):
    if row["activity"] != "practice":
        return None
    expanded = "content_type" in row.keys() and row["content_type"] is not None
    config = {key: row[key] for key in (FIELDS if expanded else BASE)}
    for flag in ("numbers", "punctuation"):
        if config[flag] is not None:
            config[flag] = bool(config[flag])
    return config


def parse_filters(args):
    """Return typed, allowlisted predicates for partial or complete categories."""
    if set(args) - set(FIELDS) - {"legacy"} or any(len(args.getlist(k)) != 1 for k in args):
        raise ValueError
    filters = args.to_dict()
    for key in ("legacy", "numbers", "punctuation"):
        if key in filters:
            if filters[key] not in ("true", "false"):
                raise ValueError
            filters[key] = filters[key] == "true"
    if "amount" in filters:
        if not re.fullmatch("[1-9][0-9]{0,3}", filters["amount"]):
            raise ValueError
        filters["amount"] = int(filters["amount"])
    if "difficulty" in filters and filters["difficulty"] not in LEVELS:
        raise ValueError
    if "content_revision" in filters and not re.fullmatch("[0-9a-f]{64}", filters["content_revision"]):
        raise ValueError
    # A partial filter must describe at least one legal category.
    for kind in (None, *COLLECTIONS):
        if "legacy" in filters and filters["legacy"] != (kind is None):
            continue
        if kind is None and set(filters).intersection(EXTRA):
            continue
        if filters.get("content_type", kind) != kind:
            continue
        authored = kind not in (None, "words")
        if authored and ("numbers" in filters or "punctuation" in filters):
            continue
        if "content_id" in filters and (not authored or not valid_id(kind, filters["content_id"])):
            continue
        for mode in (("time", "words", "passage") if authored else ("time", "words")):
            if filters.get("mode", mode) != mode:
                continue
            if "amount" in filters:
                low, high = BOUNDS.get(mode, (0, 0))
                if not low <= filters["amount"] <= high:
                    continue
            return filters
    raise ValueError


def filter_sql(filters):
    clauses, values = [], []
    if "legacy" in filters:
        clauses.append("content_type IS NULL" if filters["legacy"] else "content_type IS NOT NULL")
    for field in FIELDS:
        if field in filters:
            clauses.append(field + " = ?")
            values.append(filters[field])
    return " AND ".join(clauses), values


def leaderboard_filters(args):
    filters = parse_filters(args)
    if "legacy" in filters:
        raise ValueError
    if set(filters) == set(BASE):
        if not valid_config(filters):
            raise ValueError
        return filters | {"legacy": True}
    config = dict.fromkeys(FIELDS) | filters
    if not valid_config(config):
        raise ValueError
    return filters
