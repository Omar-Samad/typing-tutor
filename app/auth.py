"""Same-origin session bootstrap and account registration."""

import secrets
import sqlite3

from flask import Blueprint, request, session
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge
from werkzeug.security import generate_password_hash

from .config import local_secret
from .database import transaction
from .registration import InvalidField, validate_registration

auth = Blueprint("auth", __name__, url_prefix="/api/v1")


def init_app(app):
    if not app.secret_key:
        app.secret_key = secrets.token_bytes(32) if app.testing else local_secret(app.instance_path)
    app.register_blueprint(auth)


def error(status, code, message, field=None):
    return {"error": {"code": code, "message": message, "field": field}}, status


@auth.after_request
def prevent_caching(response):
    response.cache_control.no_store = True
    return response


@auth.before_request
def protect_writes():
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


@auth.get("/session")
def session_info():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return {"data": {"user": None, "csrf_token": session["csrf_token"]}}


@auth.post("/register")
def register():
    if "user_id" in session:
        return error(409, "already_signed_in", "Sign out before registering.")
    try:
        name, username, email, password = validate_registration(request.get_json())
    except RequestEntityTooLarge:
        return error(413, "too_large", "Request exceeds 128 KiB.")
    except (BadRequest, RecursionError):
        return error(400, "malformed_json", "Send valid JSON.")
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
                return error(409, "identifier_taken", "Username or email is already in use.")
    except (sqlite3.Error, OSError):
        return error(503, "storage_unavailable", "Unable to save the account. Try again later.")
    return {"data": {"registered": True}}, 201
