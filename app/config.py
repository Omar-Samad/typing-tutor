"""Local defaults for the typing tutor."""

import secrets
import socket
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def local_secret(instance_path):
    """Reuse the installation's signing key without overwriting existing data."""
    path = Path(instance_path) / "session.key"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(secrets.token_bytes(32))
    except FileExistsError:
        pass
    key = path.read_bytes()
    if len(key) != 32:
        raise RuntimeError("Invalid local session key. Check the instance directory.")
    return key


HOST = "127.0.0.1"
PORT = 5000


def check_server_port(host=HOST, port=PORT):
    """Prevent Windows from sharing a Flask listener with an older process."""
    with socket.socket() as probe:
        probe.settimeout(1)
        if probe.connect_ex((host, port)) == 0:
            raise SystemExit(
                f"Port {port} is already in use. Check http://{host}:{port}/ "
                "or stop the existing server before restarting Typing Tutor."
            )


class Config:
    PRACTICE_DIR = PROJECT_ROOT / "data" / "practice"
    WORDS_PATH = PROJECT_ROOT / "data" / "words.json"
    LESSONS_PATH = PROJECT_ROOT / "data" / "lessons.json"
    DATABASE = PROJECT_ROOT / "instance" / "typing_tutor.sqlite3"
    DEBUG = False
    MAX_CONTENT_LENGTH = 128 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
