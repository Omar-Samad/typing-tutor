"""Flask application factory."""

from flask import Flask

from . import auth, database, lessons, practice_content, reports, results
from .config import PROJECT_ROOT, Config


def create_app(test_config=None):
    """Build an independent application for local use or testing."""
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
        instance_path=str(PROJECT_ROOT / "instance"),
    )
    app.config.from_object(Config)
    if test_config is not None:
        app.config.update(test_config)
    database.init_app(app)
    lessons.init_app(app)
    practice_content.init_app(app)
    auth.init_app(app)

    @app.get("/")
    def index():
        """Temporary startup response until the landing page is ready."""
        return {"app": "Typing Tutor", "status": "running"}

    return app
