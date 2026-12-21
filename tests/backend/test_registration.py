import sqlite3
import unittest
from unittest.mock import patch

from werkzeug.security import check_password_hash

from app import create_app
from app.database import get_db, init_db


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "DATABASE": ":memory:"})
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        init_db()
        self.client = self.app.test_client()
        self.url = "/api/v1/register"
        self.payload = dict(full_name=" Demo User ", username=" Demo_1 ",
                            email=" Demo@Example.test ", password=" 123456 ",
                            confirm_password=" 123456 ")
        token = self.client.get("/api/v1/session").json["data"]["csrf_token"]
        self.headers = {"X-CSRF-Token": token}

    def post(self, **changes):
        return self.client.post(self.url, json=self.payload | changes, headers=self.headers)

    def test_register_and_stay_signed_out(self):
        response = self.post()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json, {"data": {"registered": True}})
        self.assertTrue(response.cache_control.no_store)
        row = get_db().execute("SELECT * FROM users").fetchone()
        self.assertEqual(row["full_name"], "Demo User")
        self.assertEqual(row["username"], "demo_1")
        self.assertEqual(row["email"], "demo@example.test")
        self.assertTrue(check_password_hash(row["password_hash"], self.payload["password"]))
        self.assertIsNone(self.client.get("/api/v1/session").json["data"]["user"])

    def test_duplicates(self):
        self.assertEqual(self.post().status_code, 201)
        for change in (dict(username="demo_1", email="other@example.test"),
                       dict(username="other", email="DEMO@example.test")):
            response = self.post(**change)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json["error"]["code"], "identifier_taken")
        self.assertEqual(get_db().execute("SELECT COUNT(*) FROM users").fetchone()[0], 1)

    def test_field_conflicts_and_availability(self):
        self.assertEqual(self.post().status_code, 201)
        both = self.post().json["error"]
        self.assertEqual(set(both["fields"]), {"username", "email"})
        url = self.url + "/availability"
        for field, value in (("username", "DEMO_1"), ("email", "DEMO@example.test")):
            body = {field: value}
            self.assertEqual(self.client.post(url, json=body).status_code, 403)
            checked = self.client.post(url, json=body, headers=self.headers)
            self.assertEqual(checked.json["data"]["message"], both["fields"][field])
        for body in ({"username": "new_user"}, {"email": "new@example.test"}):
            checked = self.client.post(url, json=body, headers=self.headers)
            self.assertEqual(checked.json["data"]["message"], "")
        for body in ({}, {"password": "bad"}, {"email": []}, {"username": "!"}):
            self.assertEqual(self.client.post(url, json=body, headers=self.headers).status_code, 422)

    def test_invalid_fields(self):
        for field, value in [
            ("username", "ab"), ("username", True), ("username", "a b"),
            ("email", "a@b"), ("email", "a@-b.com"), ("email", "a..b@c.test"),
            ("full_name", " "), ("full_name", "a" * 101),
            ("password", "x" * 7), ("password", "x" * 129),
            ("confirm_password", "different"),
        ]:
            with self.subTest(field=field, value=value):
                response = self.post(**{field: value})
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json["error"]["field"], field)
        self.assertEqual(self.post(user_id=1).status_code, 422)
        self.assertIsNone(get_db().execute("SELECT * FROM users").fetchone())

    def test_csrf(self):
        other = self.app.test_client()
        for client, headers in [
            (self.client, {}), (self.client, {"X-CSRF-Token": "wrong"}),
            (self.client, self.headers | {"Origin": "https://other.example"}),
            (other, self.headers),
        ]:
            response = client.post(self.url, headers=headers, json=self.payload)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.json["error"]["code"], "csrf_failed")

    def test_request_errors(self):
        for body, media, status in [
            ("{}", "text/plain", 415), ("{", "application/json", 400),
            ("[]", "application/json", 422), ("{}", "application/json", 422),
            ("x" * 131073, "application/json", 413),
        ]:
            response = self.client.post(self.url, data=body, content_type=media,
                                        headers=self.headers)
            self.assertEqual(response.status_code, status)
            self.assertIn("error", response.json)

    def test_storage_error(self):
        with patch("app.auth.transaction", side_effect=sqlite3.OperationalError("private")):
            response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private", response.data)
