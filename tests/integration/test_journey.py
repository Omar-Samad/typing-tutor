"""Run with python -m unittest discover -s tests/integration on the integrated tree."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from uuid import uuid4

from app import create_app
from app.database import init_db


ROOT = Path(__file__).resolve().parents[2]
ENGINE = Path(os.getenv("TUTOR_TEST_ENGINE", ROOT / "static/js/core/index.js")).resolve()
WORDS = Path(os.getenv("TUTOR_TEST_WORDS", ROOT / "data/words.json")).resolve()


class JourneyTests(unittest.TestCase):
    def setUp(self):
        folder = ROOT / "instance"
        folder.mkdir(exist_ok=True)
        self.db = folder / f"journey-{uuid4()}.sqlite3"
        self.addCleanup(self.db.unlink, missing_ok=True)
        self.practice = ROOT / "tests" / "integration" / "fixtures" / "practice"
        self.restart()

    def restart(self):
        app = create_app({"TESTING": True, "DATABASE": self.db, "WORDS_PATH": WORDS, "PRACTICE_DIR": self.practice})
        with app.app_context():
            init_db()
        self.client = app.test_client()
        self.token = self.get("session")["csrf_token"]

    def get(self, path):
        response = self.client.get("/api/v1/" + path)
        self.assertEqual(response.status_code, 200, response.json)
        return response.json["data"]

    def post(self, path, body, status=200):
        response = self.client.post("/api/v1/" + path, json=body,
                                    headers={"X-CSRF-Token": self.token})
        self.assertEqual(response.status_code, status, response.json)
        if status >= 400:
            return
        data = response.json["data"]
        self.token = data.get("csrf_token", self.token)
        return data

    def account(self, name, register=True):
        password = "synthetic test password"
        if register:
            self.post("register", dict(username=name, full_name=name, email=name+"@example.test",
                                       password=password, confirm_password=password), 201)
            self.post("login", dict(identifier=name, password="wrong"), 401)
        self.post("login", dict(identifier=name, password=password))

    def test_accounts_and_restart(self):
        self.account("first")
        self.assertEqual(len(self.get("lessons")["lessons"]), 120)
        self.post("logout", {})
        self.restart()
        self.account("first", register=False)
        self.assertEqual(self.get("session")["user"]["username"], "first")

    @unittest.skipUnless(ENGINE.is_file() and WORDS.is_file() and shutil.which("node"),
                         "Requires the merged JS engine, word list and Node")
    def test_engine_to_storage(self):
        self.account("first")
        inputs = dict(lesson=self.get("lessons/1")["lesson"], words=self.get("words")["words"])
        replay = Path(__file__).with_name("replay.mjs")
        output = subprocess.run(["node", str(replay), str(ENGINE)], input=json.dumps(inputs),
                                stdout=subprocess.PIPE, text=True, check=True, timeout=30)
        results = json.loads(output.stdout)
        self.assertEqual(len(results), 11)
        for body in results:
            saved = self.post("results", body, 201)
            self.assertEqual(saved["completed_count"], 1)
            for key in ("wpm", "raw_wpm", "accuracy", "passed"):
                self.assertEqual(saved["result"][key], body[key])
        self.restart()
        self.account("first", register=False)
        self.assertEqual(self.post("results", results[-1]), saved)
        self.assertEqual(len(self.get("history")["items"]), 11)
        self.assertEqual(len(self.get("bests")["items"]), 8)
        self.assertEqual(self.get("progress")["resume_lesson_id"], 2)
        self.assertEqual(self.get("dashboard")["practice_count"], 8)
        self.post("logout", {})
        self.account("second")
        self.assertEqual(self.get("history")["items"], [])
        self.assertEqual(self.get("keys")["keys"], [])
        self.assertEqual(self.get("progress")["completed_count"], 0)
        board = self.get("leaderboard?mode=time&amount=5&numbers=false&punctuation=false")
        self.assertEqual(board["items"][0]["username"], "first")
        self.assertEqual(set(board["items"][0]), {"rank", "username", "wpm", "accuracy"})


    def test_passage_lifecycle(self):
        from urllib.parse import urlencode

        self.account("reader")
        catalog = self.get("practice/content?content_type=stories")
        source = self.get("practice/content/story-001")["item"]
        self.assertEqual(catalog["items"][0]["content_revision"], source["content_revision"])
        self.assertEqual(self.get("history")["items"], [])
        request = json.loads((self.practice.parent / "passage-request.json").read_text())
        self.assertEqual(request["practice"]["content_revision"], source["content_revision"])
        self.post("results", request | {"completed": False}, 422)
        saved = self.post("results", request, 201)
        self.restart()
        self.account("reader", register=False)
        self.assertEqual(self.post("results", request), saved)
        self.assertEqual(self.get("history?mode=passage")["items"], [saved["result"]])
        self.assertEqual(self.get("bests")["items"], [saved["result"]])
        self.assertEqual(self.get("progress")["completed_count"], 0)
        query = urlencode({k: v for k, v in request["practice"].items() if v is not None})
        self.post("logout", {})
        self.account("another")
        self.assertEqual(self.get("history?mode=passage")["items"], [])
        self.assertEqual(self.get("leaderboard?" + query)["items"][0]["username"], "reader")
