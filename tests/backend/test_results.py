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


def adaptive(parent, text="ffffffffff"):
    return result(text) | {"activity": "adaptive", "lesson_id": None, "passed": None,
                           "parent_result_id": parent["result_id"]}


class ResultTestCase(unittest.TestCase):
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


class ResultTests(ResultTestCase):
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


class AdaptiveTests(ResultTestCase):
    def test_lesson_drill_and_retry(self):
        parent = result(mistakes=2)
        self.submit(parent)
        drill = adaptive(parent)
        saved = self.submit(drill)
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(saved.json["data"]["result"]["parent_result_id"], parent["result_id"])
        self.assertEqual(self.progress()["completed_count"], 0)
        self.assertEqual(self.submit(drill).status_code, 200)
        self.assertEqual(self.submit(adaptive(drill)).status_code, 422)
        self.assertEqual(self.submit(adaptive(parent, "fffffjjjjj")).status_code, 422)
        self.assertEqual(self.submit(adaptive(parent, "f" * 61)).status_code, 422)
        self.assertEqual(self.client.get("/api/v1/keys").json["data"]["keys"], [
            {"key": "f", "correct": 18, "incorrect": 2, "accuracy": 90}])

    def test_thresholds_and_ownership(self):
        for parent in (result(mistakes=1), result("ffff", practice=config(amount=1), mistakes=1)):
            self.assertEqual(self.submit(parent).status_code, 201)
            self.assertEqual(self.submit(adaptive(parent)).status_code, 422)
        parent = result(mistakes=2)
        self.assertEqual(self.submit(adaptive(parent)).status_code, 404)
        self.submit(parent)
        self.sign_in(2)
        self.assertEqual(self.submit(adaptive(parent)).status_code, 404)

    def test_practice_drill_constraints(self):
        parent = result("aaaaa", practice=config(amount=1), mistakes=1)
        self.submit(parent)
        for text in ("bbbbbbbbbb", "aaaaa11111", "aaaaaAAAAA", "aaaaa....."):
            self.assertEqual(self.submit(adaptive(parent, text)).status_code, 422)
        self.assertEqual(self.submit(adaptive(parent, "aaaaabbbbb")).status_code, 201)
        self.assertEqual(self.client.get("/api/v1/bests").json["data"]["items"], [])
        self.assertEqual(self.client.get("/api/v1/dashboard").json["data"]["practice_count"], 1)

    def test_top_three_with_corrected_errors(self):
        parent = result("aaaabbbbccccdddd", practice=config(amount=1))
        for item in parent["keys"]:
            item["incorrect"] = 1
        parent.update(incorrect_attempts=4, total_attempts=20, raw_wpm=60, accuracy=80)
        self.assertEqual(self.submit(parent).status_code, 201)
        self.assertEqual(self.submit(adaptive(parent, "abcdabcdab")).status_code, 201)
        self.assertEqual(self.submit(adaptive(parent, "abdabdabda")).status_code, 422)


class LeaderboardTests(ResultTestCase):
    url = "/api/v1/leaderboard"
    query = "mode=words&amount=1&numbers=false&punctuation=false"

    def board(self, query=None):
        response = self.client.get(self.url + "?" + (query or self.query))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        return response.json["data"]["items"]

    def test_permissions_and_query_validation(self):
        self.assertEqual(self.app.test_client().get(self.url).status_code, 401)
        self.assertEqual(self.board(), [])
        for query in ("", self.query + "&mode=words", self.query + "&user_id=2",
                      self.query.replace("words", "time"), self.query.replace("words", "test"),
                      self.query.replace("=1", "=01"), self.query.replace("=1", "=1001"),
                      self.query.replace("false", "0"), self.query.replace("false", "True")):
            self.assertEqual(self.client.get(self.url + "?" + query).status_code, 422)

    def test_categories_and_eligibility(self):
        for body in (result(), result("aaaaaaaaaa", mistakes=2, practice=config(amount=1)),
                     result("cat dog", practice=config()), result("cat", practice=config("time", 5), elapsed=5000),
                     result("7", practice=config(amount=1, numbers=True)),
                     result("Cat.", practice=config(amount=1, punctuation=True))):
            self.assertEqual(self.submit(body).status_code, 201)
        self.assertEqual(self.board(), [])
        self.assertEqual(self.board(self.query.replace("numbers=false", "numbers=true"))[0]["wpm"], 3)
        self.assertEqual(self.board(self.query.replace("punctuation=false", "punctuation=true"))[0]["wpm"], 12)
        self.assertEqual(self.board("mode=time&amount=5&numbers=false&punctuation=false")[0]["wpm"], 7.2)

    def test_best_per_user_and_accuracy_tie(self):
        self.submit(result("cat", practice=config(amount=1)))
        self.submit(result("aaaaaaaaaa", mistakes=1, practice=config(amount=1)))
        self.sign_in(2)
        self.submit(result("aaaaaaaaa", practice=config(amount=1)))
        self.assertEqual(self.board(), [
            {"rank": 1, "username": "bob", "wpm": 27, "accuracy": 100},
            {"rank": 2, "username": "alice", "wpm": 27, "accuracy": 90},
        ])

    def test_top_twenty_stable_ties(self):
        for i in range(21):
            name = f"player{i}"
            user = self.db.execute(
                "INSERT INTO users(full_name,username,email,password_hash) VALUES (?,?,?,?)",
                (name, name, name + "@example.test", "fixture")).lastrowid
            self.sign_in(user)
            self.assertEqual(self.submit(result("cat", practice=config(amount=1))).status_code, 201)
        self.db.execute("UPDATE attempts SET created_at='2026-01-02T00:00:00.000Z'")
        self.db.execute("UPDATE attempts SET created_at='2026-01-01T00:00:00.000Z' WHERE id=21")
        board = self.board()
        self.assertEqual([row["rank"] for row in board], list(range(1, 21)))
        self.assertEqual([row["username"] for row in board],
                         ["player20"] + [f"player{i}" for i in range(19)])


class ReportTests(ResultTestCase):
    def get(self, name):
        response = self.client.get("/api/v1/" + name)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        return response.json["data"]

    def test_empty_and_private(self):
        self.submit(result())
        self.submit(result("cat dog", practice=config()))
        self.assertEqual(self.get("dashboard"), {"completed_count": 1, "total": 120,
                                               "resume_lesson_id": 2, "practice_count": 1})
        self.sign_in(2)
        self.assertEqual(self.get("dashboard"), {"completed_count": 0, "total": 120,
                                               "resume_lesson_id": 1, "practice_count": 0})
        self.assertEqual(self.get("keys"), {"keys": []})
        self.assertEqual(self.get("history"), {"items": [], "next_offset": None})
        self.assertEqual(self.get("bests"), {"items": []})
        anonymous = self.app.test_client()
        for route in ("history", "keys", "dashboard", "bests"):
            self.assertEqual(anonymous.get("/api/v1/" + route).status_code, 401)

    def test_history_order_and_pagination(self):
        parent = result(mistakes=2)
        bodies = [parent, adaptive(parent), result("cat dog", practice=config())]
        for body in bodies:
            self.assertEqual(self.submit(body).status_code, 201)
        self.db.execute("UPDATE attempts SET created_at='2026-01-01T00:00:00.000Z'")
        first = self.get("history?limit=2")
        self.assertEqual(first["next_offset"], 2)
        last = self.get("history?limit=2&offset=2")
        self.assertIsNone(last["next_offset"])
        self.assertEqual([r["activity"] for r in first["items"] + last["items"]],
                         ["practice", "adaptive", "lesson"])
        self.assertNotIn("user_id", first["items"][0])
        self.assertEqual(first["items"][1]["parent_result_id"], parent["result_id"])

    def test_invalid_queries(self):
        for query in ("limit=0", "limit=101", "offset=-1", "offset=1000001", "user_id=1",
                      "limit=1&limit=2", "limit=01", "offset=1.0", "limit="):
            self.assertEqual(self.client.get("/api/v1/history?" + query).status_code, 422)
        self.assertEqual(self.client.get("/api/v1/keys?limit=1").status_code, 422)

    def test_rank_within_exact_settings(self):
        tied = result("aaaaaaaaa", practice=config(amount=1))
        timed = result("aaaaaaaaaa", mistakes=1, practice=config("time", 5), elapsed=5000)
        numeric = result("cat 2", practice=config(numbers=True))
        punct = result("Cat dog.", practice=config(punctuation=True))
        for body in (result(), result("aaaaaaaaaa", mistakes=1, practice=config(amount=1)),
                     tied, tied | {"result_id": str(uuid4())}, timed, numeric, punct,
                     result("aaaaaaaaaa", mistakes=2, practice=config(amount=1), elapsed=500)):
            self.assertEqual(self.submit(body).status_code, 201)
        self.assertEqual([r["result_id"] for r in self.get("bests")["items"]],
                         [r["result_id"] for r in (timed, tied, punct, numeric)])
