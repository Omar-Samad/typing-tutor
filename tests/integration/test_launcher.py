"""Exercise the same startup path used by python run.py."""
import sqlite3
import socket
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from run import build_server, open_when_ready
from app.config import check_server_port


class ListenerTests(unittest.TestCase):
    @patch("run.webbrowser.open")
    @patch("run.HTTPConnection")
    def test_browser_waits_for_tutor_page(self, connection, launch):
        response = connection.return_value.getresponse.return_value
        response.status = 503
        open_when_ready(5017)
        launch.assert_not_called()
        response.status = 200
        response.read.return_value = b"<title>Typing Tutor</title>"
        open_when_ready(5017)
        launch.assert_called_once_with("http://127.0.0.1:5017/")
        connection.return_value.close.assert_called()

    def test_duplicate_listener_is_rejected(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with self.assertRaisesRegex(SystemExit, "already in use"):
                check_server_port(*listener.getsockname())


class LauncherTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "review.sqlite3"
        self.config = {"TESTING": True, "DATABASE": self.path}

    def test_fresh_start_and_restart(self):
        for _ in range(2):
            client = build_server(self.config).test_client()
            landing = client.get("/")
            self.assertEqual(landing.status_code, 200)
            self.assertEqual(landing.mimetype, "text/html")
            self.assertIn(b"Typing Tutor", landing.data)
            self.assertEqual(client.get("/practice").location, "/login")
            self.assertEqual(client.get("/api/v1/session").status_code, 200)
        api = build_server(self.config, api_only=True).test_client()
        self.assertEqual(api.get("/").json["status"], "running")

    def test_existing_v1_requires_explicit_upgrade(self):
        db = sqlite3.connect(self.path)
        try:
            db.execute("PRAGMA user_version = 1")
        finally:
            db.close()
        before = self.path.read_bytes()
        with self.assertRaisesRegex(RuntimeError, "migrate-db"):
            build_server(self.config)
        self.assertEqual(before, self.path.read_bytes())
