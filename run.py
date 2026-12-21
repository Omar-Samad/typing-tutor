"""Start the local Typing Tutor web server."""

import argparse

from app import create_app
from app.config import HOST, PORT, check_server_port
from app.database import init_db


def build_server(config=None, *, api_only=False):
    if api_only:
        app = create_app(config)
    else:
        from frontend import create_site
        app = create_site(config)
    with app.app_context():
        init_db()
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-only", action="store_true", help="Serve the JSON API without pages")
    args = parser.parse_args()
    check_server_port()
    server = build_server(api_only=args.api_only)
    server.run(host=HOST, port=PORT, debug=False, load_dotenv=False)
