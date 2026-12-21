import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from app.migration import migrate, rebuild


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.path = Path("instance") / f"migration-test-{uuid4()}.sqlite3"
        self.path.parent.mkdir(exist_ok=True)
        self.addCleanup(self.clean)
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript((Path(__file__).parent / "fixtures/schema_v1.sql").read_text())
            db.execute("PRAGMA user_version=1")
            db.execute("INSERT INTO users VALUES(1,'Test','user','test@example.test','hash','time')")
            parent = str(uuid4())
            for activity in ("practice", "lesson", "adaptive"):
                lesson = activity == "lesson"
                practice = activity == "practice"
                db.execute("""INSERT INTO attempts VALUES(
                    NULL,1,?,?,?,?,?,?,?,?,5000,10,10,0,10,0,?,'time')""",
                    (parent if practice else str(uuid4()), activity, 1 if lesson else None,
                     parent if activity == "adaptive" else None, "time" if practice else None,
                     5 if practice else None, 0 if practice else None, 0 if practice else None,
                     1 if lesson else None))
            db.execute("INSERT INTO attempt_keys VALUES(1,'a',10,0)")
            db.commit()
        self.original = self.read(self.path)

    def clean(self):
        for p in self.path.parent.glob(self.path.name + ".v[12]-*.bak"):
            p.unlink()
        self.path.unlink(missing_ok=True)

    def read(self, path):
        with closing(sqlite3.connect(path)) as db:
            return [db.execute(sql).fetchall() for sql in (
                "SELECT * FROM users", "SELECT * FROM attempt_keys",
                "SELECT id,user_id,result_id,activity,parent_result_id,passed,mode,amount FROM attempts ORDER BY id",
                "PRAGMA foreign_key_check", "PRAGMA user_version")]

    def test_upgrade_backup_and_repeat(self):
        backup = migrate(self.path)
        self.assertEqual(self.read(backup), self.original)
        self.assertEqual(self.read(self.path), self.original[:-1] + [[(3,)]])
        self.assertIsNone(migrate(self.path))

    def test_v2_backup_and_upgrade(self):
        with closing(sqlite3.connect(self.path)) as db:
            rebuild(db)
            db.execute("PRAGMA user_version=2")
            db.commit()
        original = self.read(self.path)
        backup = migrate(self.path)
        self.assertEqual(self.read(backup), original)
        self.assertEqual(self.read(self.path), original[:-1] + [[(3,)]])
        self.assertIsNone(migrate(self.path))

    def test_failure_restores_original(self):
        def fail(db):
            rebuild(db)
            raise RuntimeError("simulate interrupted upgrade")
        with patch("app.migration.rebuild", fail), self.assertRaises(RuntimeError):
            migrate(self.path)
        self.assertEqual(self.read(self.path), self.original)


    def test_cli_refuses_automatic_upgrade(self):
        from app import create_app
        app = create_app({"TESTING": True, "DATABASE": self.path})
        runner = app.test_cli_runner()
        self.assertNotEqual(runner.invoke(args=["init-db"]).exit_code, 0)
        self.assertEqual(app.test_client().get("/api/v1/session").status_code, 503)
        self.assertEqual(self.read(self.path), self.original)
        self.assertEqual(runner.invoke(args=["migrate-db"]).exit_code, 0)
        self.assertEqual(runner.invoke(args=["init-db"]).exit_code, 0)

    def test_unknown_version_and_custom_objects(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA user_version=99")
            with self.assertRaises(RuntimeError):
                migrate(self.path)
            db.execute("PRAGMA user_version=1")
            db.execute("CREATE INDEX extra ON attempts(created_at)")
            with self.assertRaises(RuntimeError):
                migrate(self.path)
        self.assertEqual(self.read(self.path), self.original)
