"""Launch the real site with a temporary database for browser UI checks."""
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import logging
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from frontend import create_site
from app.database import init_db


if __name__ == "__main__":
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    with tempfile.TemporaryDirectory() as tmp:
        app = create_site({"TESTING": True, "DATABASE": Path(tmp) / "test.sqlite3"})
        with app.app_context():
            init_db()
        with make_server("127.0.0.1", 0, app, threaded=True) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                subprocess.run(["node", str(Path(__file__).with_name("journey.mjs")),
                                f"http://127.0.0.1:{server.server_port}"], check=True, timeout=300)
            finally:
                server.shutdown()
                worker.join()
