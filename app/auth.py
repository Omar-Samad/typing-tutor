"""Account routes and shared API session protection."""

import re
import secrets
import sqlite3

from flask import Blueprint, g, request, session
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge
from werkzeug.security import check_password_hash, generate_password_hash

from .config import local_secret
from .database import get_db, transaction
from .registration import InvalidField, validate_registration, valid_email

api = Blueprint("api", __name__, url_prefix="/api/v1")
auth = Blueprint("auth", __name__)
api.register_blueprint(auth)
_dummy_hash = generate_password_hash(secrets.token_urlsafe(32))


def init_app(app):
    if not app.secret_key:
        app.secret_key = secrets.token_bytes(32) if app.testing else local_secret(app.instance_path)
    app.register_blueprint(api)


def error(status, code, message, field=None):
    return {"error": {"code": code, "message": message, "field": field}}, status


@api.after_request
def prevent_caching(response):
    response.cache_control.no_store = True
    return response


@api.errorhandler(sqlite3.Error)
@api.errorhandler(OSError)
def storage_error(exc):
    return error(503, "storage_unavailable", "Storage unavailable. Try again later.")


@api.before_request
def protect_api():
    if get_db().execute("PRAGMA user_version").fetchone()[0] != 3:
        return error(503, "storage_unavailable", "Database initialization or upgrade required.")
    g.user = None
    if "user_id" in session:
        g.user = get_db().execute(
            "SELECT username, full_name, email FROM users WHERE id = ?",
            (session["user_id"],),
        ).fetchone()
        if g.user is None:
            session.clear()
    if request.endpoint not in {"api.auth.session_info", "api.auth.register", "api.auth.login",
                                "api.auth.availability"}:
        if g.user is None:
            return error(401, "login_required", "Sign in to continue.")
    if request.args and request.endpoint not in {
        "api.reports.history", "api.reports.leaderboard", "api.catalog"
    }:
        return error(422, "invalid_field", "Unexpected query parameters.")
    if request.method != "POST":
        return
    origin = request.headers.get("Origin")
    token = request.headers.get("X-CSRF-Token", "")
    if ((origin is not None and origin != request.host_url.rstrip("/"))
            or not token or not token.isascii()
            or not secrets.compare_digest(token, session.get("csrf_token", ""))):
        return error(403, "csrf_failed", "Refresh the page and try again.")
    if request.mimetype != "application/json":
        return error(415, "unsupported_media", "Send application/json.")
    try:
        g.body = request.get_json()
    except RequestEntityTooLarge:
        return error(413, "too_large", "Request exceeds 128 KiB.")
    except (BadRequest, RecursionError):
        return error(400, "malformed_json", "Send valid JSON.")


@auth.get("/session")
def session_info():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    user = dict(g.user) if g.user is not None else None
    return {"data": {"user": user, "csrf_token": session["csrf_token"]}}


@auth.post("/login")
def login():
    if g.user is not None:
        return error(409, "already_signed_in", "Sign out before signing in again.")
    body = g.body
    if not isinstance(body, dict) or set(body) != {"identifier", "password"}:
        return error(422, "invalid_field", "Send an identifier and password.")
    identifier, password = body["identifier"], body["password"]
    if not isinstance(identifier, str) or not identifier.isascii() or not 1 <= len(identifier.strip()) <= 254:
        return error(422, "invalid_field", "Enter your username or email.", "identifier")
    if not isinstance(password, str) or not 1 <= len(password) <= 128:
        return error(422, "invalid_field", "Enter your password.", "password")
    identifier = identifier.strip().lower()
    row = get_db().execute(
        "SELECT id, password_hash FROM users WHERE username = ? OR email = ?",
        (identifier, identifier),
    ).fetchone()
    # Perform the same expensive verification for unknown identifiers.
    try:
        valid = check_password_hash(row["password_hash"] if row else _dummy_hash, password)
    except UnicodeEncodeError:
        valid = False
    if not valid or row is None:
        return error(401, "invalid_credentials", "Incorrect username, email or password.")
    session.clear()
    session["user_id"] = row["id"]
    g.user = get_db().execute(
        "SELECT username, full_name, email FROM users WHERE id = ?", (row["id"],)
    ).fetchone()
    return session_info()


@auth.post("/logout")
def logout():
    if g.body != {}:
        return error(422, "invalid_field", "Send an empty object.")
    session.clear()
    g.user = None
    return session_info()


def taken_fields(db, username=None, email=None):
    row = db.execute(
        "SELECT EXISTS(SELECT 1 FROM users WHERE username=?), "
        "EXISTS(SELECT 1 FROM users WHERE email=?)", (username, email)
    ).fetchone()
    messages = {}
    if row[0]:
        messages["username"] = "This username is already taken."
    if row[1]:
        messages["email"] = "This email is already registered."
    return messages


@auth.post("/register/availability")
def availability():
    data = g.body
    if not isinstance(data, dict) or len(data) != 1 or not set(data) <= {"username", "email"}:
        return error(422, "invalid_field", "Check one username or email.")
    field, value = next(iter(data.items()))
    value = value.strip() if isinstance(value, str) else ""
    if not value.isascii() or not (valid_email(value.lower()) if field == "email"
                                   else re.fullmatch(r"[a-zA-Z0-9_]{3,32}", value)):
        return error(422, "invalid_field", "Enter a valid username or email.", field)
    messages = taken_fields(get_db(), **{field: value.lower()})
    return {"data": {"message": messages.get(field, "")}}


@auth.post("/register")
def register():
    if "user_id" in session:
        return error(409, "already_signed_in", "Sign out before registering.")
    try:
        name, username, email, password = validate_registration(g.body)
    except InvalidField as exc:
        return error(422, "invalid_field", str(exc), exc.field)

    password_hash = generate_password_hash(password)
    try:
        with transaction() as db:
            # The unique constraints also cover simultaneous registrations.
            row = db.execute(
                "INSERT INTO users(full_name, username, email, password_hash) "
                "VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
                (name, username, email, password_hash),
            )
            if not row.rowcount:
                fields = taken_fields(db, username, email)
                return {"error": {"code": "identifier_taken", "field": next(iter(fields)),
                                  "message": " ".join(fields.values()), "fields": fields}}, 409
    except (sqlite3.Error, OSError):
        return error(503, "storage_unavailable", "Unable to save the account. Try again later.")
    return {"data": {"registered": True}}, 201