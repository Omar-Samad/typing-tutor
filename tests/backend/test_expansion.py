import json
import unittest
if __package__:
    from .test_results import result
else:
    from test_results import result

from app import create_app
from app.database import get_db, init_db
from app.practice_content import COLLECTIONS, revision, unique_object, validate


def sample(kind):
    prefix = {"stories": "story-001", "paragraphs": "paragraph-001",
              "sentences": "sentence-0001", "words": "word-0001"}[kind]
    item = dict(id=prefix, difficulty="medium", text="apple")
    if kind != "words":
        item.update(text="Hi, 2!", category="example", title="Example")
    return dict(schema_version=1, content_type=kind, items=[item])


class LibraryTests(unittest.TestCase):
    def test_format(self):
        for kind in COLLECTIONS:
            data = sample(kind)
            self.assertEqual(len(validate(kind, data)), 1)
            for change in ({"schema_version": True}, {"items": []}, {"items": data["items"] * 2}):
                with self.assertRaises(ValueError):
                    validate(kind, data | change)
            for change in ({"difficulty": "expert"}, {"text": "bad\ntext"}, {"id": "../bad"}):
                with self.assertRaises(ValueError):
                    validate(kind, data | {"items": [data["items"][0] | change]})
        with self.assertRaises(ValueError):
            json.loads('{"id":1,"id":2}', object_pairs_hook=unique_object)

    def test_legacy_fallback_and_isolation(self):
        from unittest.mock import patch

        def read(path):
            if path.name == "legacy.json":
                return ["old"]
            if path.name == "words.json":
                raise FileNotFoundError
            return sample(path.stem)

        with patch("app.practice_content.read_json", side_effect=read):
            app = create_app(dict(TESTING=True, WORDS_PATH="legacy.json"))
            self.assertEqual(app.extensions["words"], ["old"])
            self.assertNotIn("words", app.extensions["practice"])
            self.assertNotEqual(app.test_cli_runner().invoke(args=["check-practice"]).exit_code, 0)
        with patch("app.practice_content.read_json", side_effect=lambda p: {} if p.name == "words.json" else sample(p.stem)):
            with self.assertLogs("app", level="WARNING"):
                app = create_app({"TESTING": True})
            self.assertIsNone(app.extensions["words"])
            self.assertIn("stories", app.extensions["practice"])


class PracticeCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "DATABASE": ":memory:"})
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        init_db()
        self.db = get_db()
        self.catalog = {k: validate(k, sample(k)) for k in COLLECTIONS}
        self.app.extensions["practice"] = self.catalog
        for name in ("alice", "bob"):
            self.db.execute("INSERT INTO users(full_name,username,email,password_hash) VALUES (?,?,?,?)",
                            (name, name, name+"@example.test", "fixture"))
        self.client = self.app.test_client()
        self.switch(1)

    def switch(self, user):
        with self.client.session_transaction() as s:
            s.update(user_id=user, csrf_token="fixture")

    def post(self, body, status=201):
        r = self.client.post("/api/v1/results", json=body, headers={"X-CSRF-Token": "fixture"})
        self.assertEqual(r.status_code, status, r.json)
        return r.json.get("data")

    def get(self, url, status=200):
        r = self.client.get("/api/v1/" + url)
        self.assertEqual(r.status_code, status, r.json)
        return r.json.get("data")


class CatalogTests(PracticeCase):
    def test_list_detail_and_words(self):
        url = "practice/content"
        self.assertEqual(self.app.test_client().get("/api/v1/" + url).status_code, 401)
        words = self.get(url + "?content_type=words")
        self.assertEqual(words["words"], ["apple"])
        self.assertEqual(words["content_revision"], revision("apple"))
        stories = self.catalog["stories"]
        stories["story-002"] = stories["story-001"] | {"id": "story-002", "text": "Two."}
        page = self.get(url + "?content_type=stories&limit=1")
        self.assertEqual(page["next_offset"], 1)
        self.assertNotIn("text", page["items"][0])
        self.assertEqual(self.get(url + "/story-001")["item"]["text"], "Hi, 2!")
        self.assertEqual(self.get(url + "?content_type=stories&difficulty=hard")["items"], [])
        self.get(url + "/story-003", 404)
        del self.catalog["stories"]
        self.get(url + "/story-001", 503)

    def test_bad_queries(self):
        for q in ("", "content_type=unknown", "content_type=words&limit=1",
                  "content_type=stories&offset=-1", "content_type=stories&limit=0",
                  "content_type=words&difficulty=bad", "content_type=words&content_type=stories"):
            self.get("practice/content?" + q, 422)


def settings(kind="stories", mode="passage"):
    item = sample(kind)["items"][0]
    words = kind == "words"
    return dict(mode=mode, amount={"time": 5, "words": 1, "passage": None}[mode],
                content_type=kind, difficulty="medium", content_revision=revision(item["text"]),
                content_id=None if words else item["id"], numbers=False if words else None,
                punctuation=False if words else None)


def run_body(kind="stories", mode="passage", elapsed=5000):
    return result(sample(kind)["items"][0]["text"], practice=settings(kind, mode), elapsed=elapsed)


class ExpandedResultTests(PracticeCase):
    def test_timeout_after_backspacing_a_suffix(self):
        for kind in ("sentences", "paragraphs", "stories"):
            body = result("Hi,", practice=settings(kind, "time"), elapsed=5000)
            body.update(target_length=1, final_correct=1, wpm=2.4)
            self.post(body)
            self.post(body, 200)

    def test_erased_keys_must_follow_the_timed_prefix(self):
        for text in ("H,", "HiX", "Hi, 2!X"):
            body = result(text, practice=settings(mode="time"), elapsed=5000)
            body.update(target_length=1, final_correct=1, wpm=2.4)
            self.post(body, 422)

    def test_authored_word_limits(self):
        for kind in ("stories", "paragraphs", "sentences"):
            config = settings(kind, "words") | {"amount": 3}
            self.post(result("Hi, 2! Hi,", practice=config))
            self.post(result("Hi, 2!", practice=config), 422)
            self.post(result("Hi,", practice=config | {"amount": 1}))
            self.assertEqual(len(self.get("history?mode=words&amount=3&content_type="+kind)["items"]), 1)

    def test_all_eight(self):
        for kind in COLLECTIONS:
            for mode in ("time", "words" if kind == "words" else "passage"):
                body = run_body(kind, mode)
                self.assertEqual(self.post(body)["result"]["practice"], body["practice"])
        self.post(result("Hi, 2! Hi", practice=settings(mode="time"), elapsed=5000))

    def test_invalid_and_stale(self):
        for changes in ({"difficulty": "easy"}, {"content_type": []}, {"amount": 1},
                        {"mode": "words", "amount": 5}, {"content_id": None}, {"numbers": False},
                        {"content_type": "words"}, {"content_revision": "bad"}):
            self.post(result("Hi, 2!", practice=settings() | changes), 422)
        self.post(result("Hi, 2", practice=settings()), 422)
        self.post(result("Hi, 3!", practice=settings()), 422)
        self.post(result("Hi, 2!", practice=settings() | {"content_revision": "a"*64}), 409)
        self.post(result("Hi, 2!", practice=settings() | {"content_id": "story-999"}), 404)
        self.post(run_body("stories", "time", 4999), 422)
        self.assertEqual(self.get("history")["items"], [])

    def test_retries_after_removal(self):
        body = run_body()
        saved = self.post(body)
        self.switch(2)
        self.post(body)
        self.switch(1)
        self.catalog.clear()
        self.assertEqual(self.post(body, 200), saved)
        self.post(body | {"practice": settings() | {"difficulty": "hard"}}, 409)
        self.post(run_body(), 503)
        self.assertEqual(len(self.get("history")["items"]), 1)


class HistoryTests(PracticeCase):
    def test_categories_and_filters(self):
        self.post(result())
        self.post(result("apple", practice=dict(mode="words", amount=1, numbers=False, punctuation=False)))
        self.post(run_body("words", "words"))
        self.post(run_body())
        self.post(run_body(elapsed=3000))
        self.post(run_body("sentences"))
        self.assertEqual(len(self.get("bests")["items"]), 4)
        self.assertEqual(len(self.get("history?legacy=true")["items"]), 1)
        self.assertEqual(len(self.get("history?legacy=false")["items"]), 4)
        page = self.get("history?mode=passage&difficulty=medium&content_type=stories&limit=1")
        self.assertEqual(page["next_offset"], 1)
        self.assertEqual(page["items"][0]["elapsed_ms"], 3000)
        self.assertEqual(len(self.get("history?content_id=story-001")["items"]), 2)
        self.assertEqual(len(self.get("history?amount=1&numbers=false")["items"]), 2)
        self.switch(2)
        self.assertEqual(self.get("history?mode=passage")["items"], [])
        self.assertEqual(self.get("bests")["items"], [])

    def test_contradictions(self):
        for q in ("legacy=true&difficulty=easy", "content_type=words&mode=passage", "amount=0",
                  "mode=words&amount=1001", "mode=time&amount=4", "content_id=../bad",
                  "mode=passage&numbers=false", "legacy=true&mode=passage", "mode=words&mode=time"):
            self.get("history?" + q, 422)

    def test_different_revisions_and_difficulty(self):
        self.post(run_body())
        item = self.catalog["stories"]["story-001"]
        item["text"] = "Changed."
        cfg = settings() | {"content_revision": revision(item["text"])}
        self.post(result(item["text"], practice=cfg))
        item["difficulty"] = "hard"
        self.post(result(item["text"], practice=cfg | {"difficulty": "hard"}))
        self.assertEqual(len(self.get("bests")["items"]), 3)


class ExpandedLeaderboardTests(PracticeCase):
    def board(self, config, status=200):
        from urllib.parse import urlencode

        query = urlencode({k: str(v).lower() if type(v) is bool else v
                           for k, v in config.items() if v is not None})
        data = self.get("leaderboard?" + query, status)
        return data and data["items"]

    def test_exact_categories(self):
        legacy = dict(mode="words", amount=1, numbers=False, punctuation=False)
        self.post(result("apple", practice=legacy))
        self.assertEqual(self.board(settings("words", "words")), [])
        for kind in COLLECTIONS:
            for mode in ("time", "words" if kind == "words" else "passage"):
                cfg = settings(kind, mode)
                self.post(run_body(kind, mode))
                self.assertEqual(len(self.board(cfg)), 1)
                self.assertEqual(self.board(cfg | {"difficulty": "hard"}), [])
                self.assertEqual(self.board(cfg | {"content_revision": "0"*64}), [])
        self.assertEqual(len(self.board(legacy)), 1)
        self.assertEqual(self.board(settings() | {"content_id": "story-002"}), [])
        for field in ("difficulty", "content_revision", "content_id", "mode", "content_type"):
            self.board({k: v for k, v in settings().items() if k != field}, 422)

    def test_top_scores_and_accuracy(self):
        self.post(result("Hi, 2!", practice=settings(), mistakes=1))
        self.assertEqual(self.board(settings()), [])
        self.post(run_body())
        self.post(run_body(elapsed=3000))
        self.switch(2)
        self.post(run_body(elapsed=2000))
        self.assertEqual(self.board(settings()), [
            dict(username="bob", rank=1, wpm=36, accuracy=100),
            dict(username="alice", rank=2, wpm=24, accuracy=100)])


class ReleaseValidationTests(PracticeCase):
    def test_release_check_reports_partial_library(self):
        response = self.app.test_cli_runner().invoke(args=["check-practice"])
        self.assertNotEqual(response.exit_code, 0)
        self.assertIn("stories: 1/150", response.output)

    def test_corrected_passage_error(self):
        body = run_body()
        body["keys"][0]["incorrect"] += 1
        body.update(incorrect_attempts=1, total_attempts=7, raw_wpm=16.8, accuracy=600/7)
        self.post(body)
        self.assertEqual(self.get("bests")["items"], [])
        self.assertEqual(self.get("history")["items"][0]["incorrect_attempts"], 1)

    def test_partial_and_inapplicable_fields(self):
        for key in ("difficulty", "content_id", "content_revision"):
            body = run_body()
            del body["practice"][key]
            self.post(body, 422)
        for config in (settings("words", "words") | {"mode": "passage", "amount": None},
                       settings() | {"punctuation": True}, settings() | {"difficulty": "unknown"}):
            self.post(run_body() | {"practice": config}, 422)
        self.assertEqual(self.get("history")["items"], [])
