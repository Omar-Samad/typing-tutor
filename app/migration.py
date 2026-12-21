"""Explicit v1 or v2 to v3 upgrade. Never called automatically on application startup."""
import sqlite3
from contextlib import closing
from uuid import uuid4

from .database import schema_statements


def verify_schema(db, version):
    tables = {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'")}
    if tables != {"users", "attempts", "attempt_keys"}:
        raise RuntimeError("Unexpected database tables.")
    for table, names in (
        ("users", "id full_name username email password_hash created_at"),
        ("attempt_keys", "attempt_id expected_key correct incorrect"),
    ):
        if [r[1] for r in db.execute(f"PRAGMA table_info({table})")] != names.split():
            raise RuntimeError(f"Unexpected {table} columns.")
    columns = {r[1] for r in db.execute("PRAGMA table_info(attempts)")}
    expected = set("id user_id result_id activity lesson_id parent_result_id mode amount numbers "
                   "punctuation elapsed_ms target_length final_correct final_incorrect "
                   "correct_attempts incorrect_attempts passed created_at".split())
    if version >= 2:
        expected.update(("content_type", "difficulty", "content_id", "content_revision"))
    if columns != expected:
        raise RuntimeError("Unexpected attempt columns.")


def integrity(db):
    if (db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or db.execute("PRAGMA foreign_key_check").fetchone()):
        raise RuntimeError("Database integrity check failed.")


def table_counts(db):
    return tuple(db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
                 for name in ("users", "attempts", "attempt_keys"))


def rebuild(db):
    # Only the attempts table and its four standard indexes are replaced.
    statements = list(schema_statements())
    create = next(s for s in statements if s.startswith("CREATE TABLE attempts ("))
    db.execute(create.replace("CREATE TABLE attempts (", "CREATE TABLE attempts_new (", 1))
    columns = ", ".join(row[1] for row in db.execute("PRAGMA table_info(attempts)"))
    db.execute(f"INSERT INTO attempts_new ({columns}) SELECT {columns} FROM attempts")
    if db.execute(f"SELECT {columns} FROM attempts EXCEPT SELECT {columns} FROM attempts_new").fetchone():
        raise RuntimeError("Attempt copy mismatch.")
    db.execute("DROP TABLE attempts")
    db.execute("ALTER TABLE attempts_new RENAME TO attempts")
    for statement in statements:
        if statement.startswith("CREATE INDEX"):
            db.execute(statement)


def migrate(path):
    if not path.is_file():
        raise RuntimeError("No existing database to upgrade.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, isolation_level=None)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (1, 2, 3):
            raise RuntimeError("Unknown database version.")
        verify_schema(db, version)
        integrity(db)
        if version == 3:
            return None
        objects = dict(db.execute(
            "SELECT name,type FROM sqlite_master WHERE tbl_name='attempts' "
            "AND type IN ('index','trigger') AND name NOT GLOB 'sqlite_*'"))
        if objects != dict.fromkeys(("history", "progress", "parents", "categories"), "index"):
            raise RuntimeError("Custom or missing indexes or triggers. Review manually.")
        if db.execute("SELECT 1 FROM sqlite_master WHERE type IN ('view','trigger')").fetchone():
            raise RuntimeError("Review custom views or triggers before migration.")
        before = db.execute("PRAGMA data_version").fetchone()
        backup = path.with_name(f"{path.name}.v{version}-{uuid4().hex}.bak")
        backup.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(backup)) as copy:
            db.backup(copy)
            verify_schema(copy, version)
            integrity(copy)
        db.execute("PRAGMA foreign_keys=OFF")
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if before != db.execute("PRAGMA data_version").fetchone():
                    raise RuntimeError("Database changed during backup. Stop all writers.")
                counts = table_counts(db)
                rebuild(db)
                if counts != table_counts(db):
                    raise RuntimeError("Row counts changed during migration.")
                verify_schema(db, 3)
                integrity(db)
                db.execute("PRAGMA user_version=3")
        finally:
            db.execute("PRAGMA foreign_keys=ON")
        return backup
