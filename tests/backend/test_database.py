import sqlite3
import unittest
from unittest.mock import patch
from uuid import uuid4

from app import create_app
from app.database import get_db, init_db, transaction


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "DATABASE": ":memory:"})
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        self.db = get_db()

    def user(self, name="demo", email="demo@example.test"):
        return self.db.execute(
            "INSERT INTO users(full_name, username, email, password_hash) "
            "VALUES ('Demo User', ?, ?, 'test-only')", (name, email)
        ).lastrowid

    def attempt(self, **changes):
        values = dict(user_id=1, result_id=str(uuid4()), activity="lesson",
                      lesson_id=1, passed=1, parent_result_id=None, mode=None,
                      amount=None, numbers=None, punctuation=None, elapsed_ms=5000,
                      target_length=10, final_correct=9, final_incorrect=1,
                      correct_attempts=9, incorrect_attempts=1)
        values.update(changes)
        self.db.execute(
            """INSERT INTO attempts (
                user_id,result_id,activity,lesson_id,passed,parent_result_id,
                mode,amount,numbers,punctuation,elapsed_ms,target_length,
                final_correct,final_incorrect,correct_attempts,incorrect_attempts
            ) VALUES (
                :user_id,:result_id,:activity,:lesson_id,:passed,:parent_result_id,
                :mode,:amount,:numbers,:punctuation,:elapsed_ms,:target_length,
                :final_correct,:final_incorrect,:correct_attempts,:incorrect_attempts
            )""", values)
        return values["result_id"]

    def test_repeat_initialization(self):
        init_db()
        self.user()
        init_db()
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], 3)
        row = self.db.execute("SELECT * FROM users").fetchone()
        self.assertEqual(row["username"], "demo")
        self.assertTrue(row["created_at"].endswith("Z"))

    def test_context_lifetime(self):
        self.assertIs(get_db(), self.db)
        with self.app.app_context():
            other = get_db()
            self.assertIsNot(other, self.db)
            self.assertEqual(other.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        with self.assertRaises(sqlite3.ProgrammingError):
            other.execute("SELECT 1")

    def test_reject_unknown_or_incomplete_schema(self):
        self.db.execute("CREATE TABLE legacy (value TEXT)")
        for version in (0, 1, 2, 3):
            self.db.execute(f"PRAGMA user_version = {version}")
            with self.assertRaises(RuntimeError):
                init_db()
            self.assertEqual(self.db.execute("SELECT count(*) FROM sqlite_master").fetchone()[0], 1)

    def test_failed_initialization_rolls_back(self):
        with patch("app.database.Path.read_text", return_value="CREATE TABLE partial (x);\nBAD SQL;"):
            with self.assertRaises(sqlite3.Error):
                init_db()
        init_db()
        self.assertIsNone(self.db.execute("SELECT name FROM sqlite_master WHERE name='partial'").fetchone())

    def test_account_uniqueness(self):
        init_db()
        self.user()
        with self.assertRaises(sqlite3.IntegrityError):
            self.user("DEMO", "other@example.test")
        with self.assertRaises(sqlite3.IntegrityError):
            self.user("other", "DEMO@example.test")

    def test_lesson_rules(self):
        init_db()
        self.user()
        result = self.attempt()
        self.attempt(lesson_id=120, incorrect_attempts=2, passed=0)
        for change in (dict(lesson_id=121), dict(lesson_id=None), dict(passed=0),
                       dict(user_id=2), dict(result_id=result), dict(elapsed_ms=0),
                       dict(target_length=9), dict(correct_attempts=8), dict(numbers=0)):
            with self.subTest(change=change), self.assertRaises(sqlite3.IntegrityError):
                self.attempt(**change)

    def test_practice_configuration(self):
        init_db()
        self.user()
        config = dict(activity="practice", lesson_id=None, passed=None,
                      mode="time", amount=5, numbers=0, punctuation=1)
        self.attempt(**config)
        self.attempt(**(config | dict(mode="words", amount=1000)))
        for change in (dict(amount=4, elapsed_ms=4000), dict(elapsed_ms=4999),
                       dict(numbers=None), dict(mode="words", amount=1001)):
            with self.subTest(change=change), self.assertRaises(sqlite3.IntegrityError):
                self.attempt(**(config | change))

    def test_adaptive_parent_must_belong_to_user(self):
        init_db()
        self.user()
        self.user("other", "other@example.test")
        parent = self.attempt()
        config = dict(activity="adaptive", parent_result_id=parent, lesson_id=None, passed=None)
        self.attempt(**config)
        with self.assertRaises(sqlite3.IntegrityError):
            self.attempt(user_id=2, **config)

    def test_key_error_rolls_back_whole_result(self):
        init_db()
        self.user()
        with self.assertRaises(sqlite3.IntegrityError):
            with transaction() as db:
                self.attempt()
                db.execute("INSERT INTO attempt_keys VALUES (1,'f',9,1)")
                db.execute("INSERT INTO attempt_keys VALUES (1,'f',9,1)")
        self.assertIsNone(self.db.execute("SELECT * FROM attempts").fetchone())
        self.assertIsNone(self.db.execute("SELECT * FROM attempt_keys").fetchone())
