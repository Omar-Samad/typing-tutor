import unittest
from copy import deepcopy
from uuid import uuid4

from werkzeug.security import generate_password_hash

from app import create_app
from app.database import get_db, init_db
from app.lessons import validate_lessons


class SessionLessonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password_hash = generate_password_hash("demo pass")

    def setUp(self):
        self.app = create_app({"TESTING": True, "DATABASE": ":memory:"})
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        init_db()
        for name in ("alice", "bob"):
            get_db().execute(
                "INSERT INTO users(full_name,username,email,password_hash) VALUES (?,?,?,?)",
                (name.title(), name, name + "@example.test", self.password_hash),
            )
        self.client = self.app.test_client()
        self.token = self.get("session").json["data"]["csrf_token"]

    def get(self, path):
        return self.client.get("/api/v1/" + path)

    def post(self, path, body):
        return self.client.post("/api/v1/" + path, json=body,
                                headers={"X-CSRF-Token": self.token})

    def login(self, identifier="alice"):
        response = self.post("login", {"identifier": identifier, "password": "demo pass"})
        self.assertEqual(response.status_code, 200)
        self.token = response.json["data"]["csrf_token"]
        return response.json["data"]

    def test_login_rotation_logout(self):
        old = self.token
        data = self.login(" ALICE@EXAMPLE.TEST ")
        self.assertNotEqual(old, self.token)
        self.assertEqual(data["user"], {"username": "alice", "full_name": "Alice",
                                        "email": "alice@example.test"})
        self.assertEqual(self.get("session").json["data"], data)
        self.assertEqual(self.post("login", {}).status_code, 409)
        self.assertEqual(self.post("register", {}).status_code, 409)
        self.assertEqual(self.post("logout", {"user_id": 2}).status_code, 422)
        current = self.token
        self.token = old
        self.assertEqual(self.post("logout", {}).status_code, 403)
        self.token = current
        logout = self.post("logout", {}).json["data"]
        self.assertIsNone(logout["user"])
        self.assertNotEqual(current, logout["csrf_token"])
        self.assertEqual(self.post("login", {}).status_code, 403)
        self.assertEqual(self.get("lessons").status_code, 401)

    def test_credentials_and_payloads(self):
        errors = []
        for name in ("alice", "unknown"):
            response = self.post("login", {"identifier": name, "password": "wrong"})
            self.assertEqual(response.status_code, 401)
            errors.append(response.json)
        self.assertEqual(*errors)
        for body in ({}, {"identifier": True, "password": "x"},
                     {"identifier": "alice", "password": "demo pass", "user_id": 1}):
            self.assertEqual(self.post("login", body).status_code, 422)
        self.assertEqual(self.get("lessons/1").status_code, 401)

    def test_removed_user_loses_access(self):
        self.login()
        get_db().execute("DELETE FROM users WHERE username='alice'")
        self.assertEqual(self.get("lessons").status_code, 401)
        self.assertIsNone(self.get("session").json["data"]["user"])

    def test_lesson_catalog_and_boundaries(self):
        self.login(" ALICE ")
        response = self.get("lessons")
        self.assertTrue(response.cache_control.no_store)
        items = response.json["data"]["lessons"]
        self.assertEqual([item["id"] for item in items], list(range(1, 121)))
        self.assertFalse(any(item["completed"] for item in items))
        for number in (1, 120):
            detail = self.get(f"lessons/{number}").json["data"]["lesson"]
            self.assertEqual(detail["id"], number)
            self.assertEqual(detail["min_accuracy"], 90)
        for invalid in ("0", "-1", "001", "121", "abc", "2.5"):
            self.assertEqual(self.get("lessons/" + invalid).status_code, 404)
        self.assertEqual(self.get("lessons?user_id=2").status_code, 422)

    def test_completion_is_private(self):
        get_db().execute(
            """INSERT INTO attempts(user_id,result_id,activity,lesson_id,passed,
               elapsed_ms,target_length,final_correct,final_incorrect,
               correct_attempts,incorrect_attempts)
               VALUES (1,?,'lesson',1,1,5000,10,10,0,10,0)""", (str(uuid4()),))
        self.login()
        self.assertTrue(self.get("lessons/1").json["data"]["completed"])
        self.token = self.post("logout", {}).json["data"]["csrf_token"]
        self.login("bob")
        self.assertFalse(self.get("lessons/1").json["data"]["completed"])
        self.assertFalse(self.get("lessons").json["data"]["lessons"][0]["completed"])

    def test_reject_bad_curriculum(self):
        records = self.app.extensions["lessons"]
        with self.assertRaises(ValueError):
            validate_lessons(records[:-1])
        for change in ({"id": True}, {"category": "upper"}, {"new_keys": ["f", "f"]},
                       {"text": "fa"}, {"allowed_keys": ["f", "a"]}, {"min_accuracy": 89},
                       {"text": "f\n"}, {"finger_map": "unknown"}, {"text": "f" * 601}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_lessons([records[0] | change, *records[1:]])
        duplicate = deepcopy(records)
        duplicate[1]["id"] = 1
        with self.assertRaises(ValueError):
            validate_lessons(duplicate)

    def test_missing_curriculum(self):
        with self.assertLogs("app", level="ERROR"):
            app = create_app({"TESTING": True, "LESSONS_PATH": "missing-file.invalid"})
        self.assertIsNone(app.extensions["lessons"])
        self.login()
        self.app.extensions["lessons"] = None
        self.assertEqual(self.get("lessons").status_code, 503)
