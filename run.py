"""Start the local Typing Tutor web server."""

import argparse
import os
import threading
import webbrowser
from http.client import HTTPConnection, HTTPException

from werkzeug.serving import make_server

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


def open_when_ready(port):
    url = f"http://{HOST}:{port}/"
    connection = HTTPConnection(HOST, port, timeout=10)
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        if response.status == 200 and b"Typing Tutor" in response.read():
            if webbrowser.open(url):
                return
    except (HTTPException, OSError, webbrowser.Error):
        pass
    finally:
        connection.close()
    print(f"Could not open the browser automatically. Open {url} manually.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--api-only", action="store_true", help="Serve the JSON API without pages")
    modes.add_argument("--open-browser", action="store_true", help="Open the site once it responds")
    parser.add_argument("--port", type=int, default=os.environ.get("TYPING_TUTOR_PORT", PORT))
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port between 1 and 65535.")
    check_server_port(HOST, args.port)
    server = build_server(api_only=args.api_only)
    if args.open_browser:
        with make_server(HOST, args.port, server, threaded=True) as listener:
            print(f"Typing Tutor is running at http://{HOST}:{args.port}/")
            print("Keep this window open. Press Ctrl+C here to stop Typing Tutor.")
            threading.Thread(target=open_when_ready, args=(args.port,), daemon=True).start()
            listener.serve_forever()
    else:
        server.run(host=HOST, port=args.port, debug=False, load_dotenv=False)
