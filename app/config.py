"""Local defaults for the typing tutor."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
PORT = 5000


class Config:
    DATABASE = PROJECT_ROOT / "instance" / "typing_tutor.sqlite3"
    DEBUG = False
    MAX_CONTENT_LENGTH = 128 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
