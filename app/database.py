"""Request-scoped SQLite connections and non-destructive initialization."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        path = current_app.config["DATABASE"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, timeout=5, isolation_level=None)
        g.db = db
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction():
    """Commit a complete write operation or roll it back on failure."""
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")
        yield db


def init_db():
    with transaction() as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        objects = dict(db.execute(
            "SELECT name, type FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'"
        ))
        if version == 1:
            required = ("users", "attempts", "attempt_keys")
            if any(objects.get(name) != "table" for name in required):
                raise RuntimeError("Incomplete SQLite v1 schema. Check the database path.")
            return
        if version or objects:
            raise RuntimeError("Unrecognized SQLite schema. No migration was performed.")

        # executescript can implicitly commit the transaction before running DDL.
        sql = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        statement = ""
        for line in sql.splitlines(keepends=True):
            statement += line
            if sqlite3.complete_statement(statement):
                db.execute(statement)
                statement = ""
        if statement.strip():
            raise RuntimeError("Incomplete schema statement.")
        db.execute("PRAGMA user_version = 1")


def init_app(app):
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_command():
        """Create an empty schema or check the existing version."""
        try:
            init_db()
        except (RuntimeError, sqlite3.Error, OSError) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo("SQLite schema v1 ready.")
