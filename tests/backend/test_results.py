import unittest
from collections import Counter
from uuid import uuid4

from app import create_app
from app.database import get_db, init_db


def result(text="ffffffffff", lesson_id=1, mistakes=0, practice=None, elapsed=4000):
    length = len(text)
    correct = length - mistakes
    return {
        "result_id": str(uuid4()), "activity": "practice" if practice else "lesson",
        "lesson_id": None if practice else lesson_id, "practice": practice,
        "parent_result_id": None, "elapsed_ms": elapsed, "target_length": length,
        "final_correct": correct, "final_incorrect": mistakes,
        "correct_attempts": correct, "incorrect_attempts": mistakes,
        "total_attempts": length, "wpm": correct * 12000 / elapsed,
        "raw_wpm": length * 12000 / elapsed, "accuracy": correct * 100 / length,
        "passed": None if practice else correct * 10 >= 9 * length,
        "keys": [{"key": k, "correct": n - (mistakes if k == text[0] else 0),
                  "incorrect": mistakes if k == text[0] else 0}
                 for k, n in sorted(Counter(text).items())],
    }


def config(mode="words", amount=2, numbers=False, punctuation=False):
    return dict(mode=mode, amount=amount, numbers=numbers, punctuation=punctuation)


class ResultTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "DATABASE": ":memory:"})
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        init_db()
        self.db = get_db()
        for name in ("alice", "bob"):
            self.db.execute(
                "INSERT INTO users(full_name,username,email,password_hash) VALUES (?,?,?,?)",
                (name, name, name + "@example.test", "fixture"))
        self.client = self.app.test_client()
        self.sign_in(1)

    def sign_in(self, user):
        with self.client.session_transaction() as session:
            session.update(user_id=user, csrf_token="test-token")

    def submit(self, payload):
        return self.client.post("/api/v1/results", json=payload,
                                headers={"X-CSRF-Token": "test-token"})

    def progress(self):
        return self.client.get("/api/v1/progress").json["data"]

    def test_access(self):
        anonymous = self.app.test_client()
        self.assertEqual(anonymous.get("/api/v1/progress").status_code, 401)
        self.assertEqual(anonymous.post("/api/v1/results", json=result()).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/results", json=result()).status_code, 403)
        self.assertEqual(self.submit(result() | {"user_id": 2}).status_code, 422)

    def test_gap_failure_and_repeat(self):
        self.assertEqual(self.progress()["resume_lesson_id"], 1)
        self.assertEqual(self.submit(result("j" * 10, 2)).status_code, 201)
        self.assertEqual(self.progress()["resume_lesson_id"], 1)
        self.assertFalse(self.submit(result(mistakes=2)).json["data"]["result"]["passed"])
        self.assertEqual(self.progress()["completed_ids"], [2])
        self.assertTrue(self.submit(result(mistakes=1)).json["data"]["result"]["passed"])
        self.submit(result(mistakes=3))
        self.assertEqual(self.progress(), {"completed_ids": [1, 2], "completed_count": 2,
                                           "total": 120, "resume_lesson_id": 3})
        self.assertTrue(self.client.get("/api/v1/lessons/1").json["data"]["completed"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM attempts").fetchone()[0], 4)

    def test_all_lessons(self):
        for item in self.app.extensions["lessons"]:
            response = self.submit(result(item["text"], item["id"]))
            self.assertEqual(response.status_code, 201, item["id"])
        self.assertEqual(self.progress()["completed_count"], 120)
        self.assertIsNone(self.progress()["resume_lesson_id"])

    def test_replay_and_isolation(self):
        body = result()
        first = self.submit(body)
        retry = self.submit(body)
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(first.json, retry.json)
        changed = result(mistakes=1) | {"result_id": body["result_id"]}
        self.assertEqual(self.submit(changed).status_code, 409)
        self.assertEqual(self.db.execute("SELECT count(*) FROM attempt_keys").fetchone()[0], 1)
        self.sign_in(2)
        self.assertEqual(self.progress()["completed_count"], 0)
        self.assertEqual(self.submit(changed).status_code, 201)

    def test_corrected_word_error(self):
        body = result("cat dog", practice=config())
        body.update(total_attempts=8, incorrect_attempts=1, accuracy=87.5, raw_wpm=24)
        body["keys"][1]["incorrect"] = 1
        response = self.submit(body)
        self.assertEqual(response.status_code, 201)
        summary = response.json["data"]["result"]
        self.assertEqual((summary["wpm"], summary["raw_wpm"], summary["accuracy"]), (21, 24, 87.5))
        self.assertEqual(summary["practice"], config())
        self.assertNotIn("keys", summary)
        self.assertEqual(self.progress()["completed_count"], 0)
        self.assertEqual(self.submit(body).status_code, 200)
        body["keys"][1]["incorrect"] = 0
        body["keys"][2]["incorrect"] = 1
        self.assertEqual(self.submit(body).status_code, 409)

    def test_practice_boundaries(self):
        for seconds in (4, 5, 3600, 3601):
            response = self.submit(result("cat", practice=config("time", seconds), elapsed=seconds*1000))
            self.assertEqual(response.status_code, 201 if seconds in (5, 3600) else 422)
        for n in (0, 1, 1000, 1001):
            body = result(" ".join(["a"] * max(n, 1)), practice=config(amount=n))
            self.assertEqual(self.submit(body).status_code, 201 if n in (1, 1000) else 422)
        for text, numeric, punct in (("cat 2", True, False), ("Cat dog.", False, True),
                                     ("Cat 2.", True, True)):
            body = result(text, practice=config(numbers=numeric, punctuation=punct))
            self.assertEqual(self.submit(body).status_code, 201)

    def test_invalid_results(self):
        for change in ({"passed": 1}, {"total_attempts": True}, {"elapsed_ms": 0},
                       {"lesson_id": 121}, {"result_id": "bad"}, {"keys": [None]},
                       {"raw_wpm": 45}, {"accuracy": 101}, {"wpm": False},
                       {"final_correct": 9}, {"activity": "adaptive"}):
            with self.subTest(change=change):
                self.assertEqual(self.submit(result() | change).status_code, 422)
        for body in (result("f"), result("g"*10), result("cat", practice=config()),
                     result("Cat dog.", practice=config()), result("cat 7", practice=config()),
                     result("cat", practice=config("time", 5), elapsed=4999),
                     result("cat dog", practice=config(numbers=1))):
            self.assertEqual(self.submit(body).status_code, 422)
        self.assertIsNone(self.db.execute("SELECT * FROM attempts").fetchone())

    def test_key_failure_rolls_back(self):
        self.db.execute("""CREATE TRIGGER reject_keys BEFORE INSERT ON attempt_keys
                           BEGIN SELECT RAISE(ABORT, 'test failure'); END""")
        self.assertEqual(self.submit(result()).status_code, 503)
        self.assertIsNone(self.db.execute("SELECT * FROM attempts").fetchone())
