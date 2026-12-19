import unittest
from pathlib import Path

from app import create_app
from app.config import HOST, PORT


class StartupTests(unittest.TestCase):
    def test_home(self):
        client = create_app({"TESTING": True}).test_client()
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"app": "Typing Tutor", "status": "running"})

    def test_local_defaults(self):
        app = create_app()
        self.assertEqual((HOST, PORT), ("127.0.0.1", 5000))
        self.assertFalse(app.debug)
        self.assertEqual(app.config["MAX_CONTENT_LENGTH"], 131072)

    def test_project_paths(self):
        root = Path(__file__).resolve().parents[2]
        app = create_app()
        self.assertEqual(Path(app.template_folder), root / "templates")
        self.assertEqual(Path(app.static_folder), root / "static")
        self.assertEqual(Path(app.instance_path), root / "instance")

    def test_overrides_are_isolated(self):
        app = create_app({"TESTING": True, "MAX_CONTENT_LENGTH": 10})
        self.assertTrue(app.testing)
        self.assertEqual(app.config["MAX_CONTENT_LENGTH"], 10)
        self.assertFalse(create_app().testing)
        self.assertEqual(create_app().config["MAX_CONTENT_LENGTH"], 131072)
