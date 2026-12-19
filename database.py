import sqlite3
import hashlib
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "typing_tutor.db")


def hash_password(password: str) -> str:
    """Hash password with SHA-256 and a static salt so it is never stored in plain text."""
    salted = f"typing_tutor_salt::{password}".encode("utf-8")
    return hashlib.sha256(salted).hexdigest()


class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.create_tables()

    def create_tables(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lesson_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                lesson_id INTEGER NOT NULL,
                best_wpm REAL DEFAULT 0,
                best_accuracy REAL DEFAULT 0,
                completed INTEGER DEFAULT 0,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, lesson_id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS practice_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                mode TEXT NOT NULL,
                wpm REAL NOT NULL,
                accuracy REAL NOT NULL,
                errors INTEGER NOT NULL,
                time_taken REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS mistake_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                expected_char TEXT NOT NULL,
                count INTEGER DEFAULT 1,
                UNIQUE(user_id, expected_char),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        self.conn.commit()

    def register_user(self, username: str, password: str) -> tuple[bool, str]:
        username = username.strip()
        if len(username) < 3 or len(password) < 4:
            return False, "Username must be >= 3 chars and password >= 4 chars."
        try:
            self.conn.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, hash_password(password), datetime.now().strftime("%Y-%m-%d %H:%M"))
            )
            self.conn.commit()
            return True, "Account created successfully!"
        except sqlite3.IntegrityError:
            return False, "Username already exists."

    def login_user(self, username: str, password: str):
        cur = self.conn.execute(
            "SELECT id, username FROM users WHERE username = ? AND password_hash = ?",
            (username.strip(), hash_password(password))
        )
        row = cur.fetchone()
        return dict(row) if row else None

    def save_lesson_progress(self, user_id: int, lesson_id: int, wpm: float, accuracy: float):
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur = self.conn.execute(
            "SELECT best_wpm, best_accuracy FROM lesson_progress WHERE user_id = ? AND lesson_id = ?",
            (user_id, lesson_id)
        )
        existing = cur.fetchone()
        if existing:
            best_wpm = max(existing["best_wpm"], wpm)
            best_acc = max(existing["best_accuracy"], accuracy)
            self.conn.execute("""
                UPDATE lesson_progress
                SET best_wpm = ?, best_accuracy = ?, completed = 1, updated_at = ?
                WHERE user_id = ? AND lesson_id = ?
            """, (best_wpm, best_acc, now, user_id, lesson_id))
        else:
            self.conn.execute("""
                INSERT INTO lesson_progress (user_id, lesson_id, best_wpm, best_accuracy, completed, updated_at)
                VALUES (?, ?, ?, ?, 1, ?)
            """, (user_id, lesson_id, wpm, accuracy, now))
        self.conn.commit()

    def get_completed_lessons(self, user_id: int) -> dict:
        cur = self.conn.execute(
            "SELECT lesson_id, best_wpm, best_accuracy FROM lesson_progress WHERE user_id = ? AND completed = 1",
            (user_id,)
        )
        return {row["lesson_id"]: dict(row) for row in cur.fetchall()}

    def save_practice_result(self, user_id: int, mode: str, wpm: float, accuracy: float, errors: int, time_taken: float):
        self.conn.execute("""
            INSERT INTO practice_history (user_id, mode, wpm, accuracy, errors, time_taken, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, mode, round(wpm, 1), round(accuracy, 1), errors, round(time_taken, 1),
              datetime.now().strftime("%Y-%m-%d %H:%M")))
        self.conn.commit()

    def log_mistakes(self, user_id: int, mistake_counts: dict):
        for ch, cnt in mistake_counts.items():
            if not ch or ch == "\n":
                continue
            self.conn.execute("""
                INSERT INTO mistake_logs (user_id, expected_char, count)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, expected_char)
                DO UPDATE SET count = count + excluded.count
            """, (user_id, ch, cnt))
        self.conn.commit()

    def get_top_mistakes(self, user_id: int, limit: int = 5) -> list[tuple[str, int]]:
        cur = self.conn.execute(
            "SELECT expected_char, count FROM mistake_logs WHERE user_id = ? ORDER BY count DESC LIMIT ?",
            (user_id, limit)
        )
        return [(row["expected_char"], row["count"]) for row in cur.fetchall()]

    def get_user_history(self, user_id: int, limit: int = 20) -> list[dict]:
        cur = self.conn.execute(
            "SELECT mode, wpm, accuracy, errors, time_taken, created_at FROM practice_history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit)
        )
        return [dict(r) for r in cur.fetchall()]

    def get_user_summary(self, user_id: int) -> dict:
        cur = self.conn.execute("""
            SELECT COUNT(*) AS sessions,
                   COALESCE(MAX(wpm), 0) AS best_wpm,
                   COALESCE(AVG(accuracy), 0) AS avg_accuracy
            FROM practice_history WHERE user_id = ?
        """, (user_id,))
        row = dict(cur.fetchone())
        completed = self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM lesson_progress WHERE user_id = ? AND completed = 1",
            (user_id,)
        ).fetchone()["cnt"]
        row["lessons_completed"] = completed
        return row

    def get_leaderboard(self, limit: int = 20) -> list[dict]:
        cur = self.conn.execute("""
            SELECT u.username,
                   ROUND(MAX(p.wpm), 1) AS best_wpm,
                   ROUND(AVG(p.accuracy), 1) AS avg_accuracy
            FROM users u
            JOIN practice_history p ON u.id = p.user_id
            GROUP BY u.id
            ORDER BY best_wpm DESC, avg_accuracy DESC
            LIMIT ?
        """, (limit,))
        return [dict(r) for r in cur.fetchall()]