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


def schema_statements():
    # executescript would implicitly commit an open transaction.
    statement = ""
    for line in Path(__file__).with_name("schema.sql").read_text(encoding="utf-8").splitlines(True):
        statement += line
        if sqlite3.complete_statement(statement):
            yield statement.strip()
            statement = ""
    if statement.strip():
        raise RuntimeError("Incomplete schema statement.")


def init_db():
    with transaction() as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        objects = dict(db.execute(
            "SELECT name, type FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'"
        ))
        if version in (1, 2):
            raise RuntimeError(f"Existing v{version} database. Review the backup procedure and run migrate-db.")
        if version == 3:
            from .migration import verify_schema
            verify_schema(db, version)
            return
        if version or objects:
            raise RuntimeError("Unrecognized SQLite schema. No migration was performed.")
        for statement in schema_statements():
            db.execute(statement)
        db.execute("PRAGMA user_version = 3")


def init_app(app):
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_command():
        """Create an empty schema or check the existing version."""
        try:
            init_db()
        except (RuntimeError, sqlite3.Error, OSError) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo("SQLite schema v3 ready.")


    @app.cli.command("migrate-db")
    def migrate_command():
        """Back up and migrate a stopped local v1 or v2 installation."""
        from .migration import migrate
        try:
            backup = migrate(Path(app.config["DATABASE"]))
        except (RuntimeError, sqlite3.Error, OSError) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"Database upgraded. Backup: {backup}" if backup else "Already at v3.")
