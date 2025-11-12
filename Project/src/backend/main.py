from __future__ import annotations

import os

from flask import Flask, jsonify
from flask_cors import CORS


def create_app() -> Flask:
    """Create and configure the Flask application.

    This simplified version intentionally avoids loading `.env` files because
    you indicated you don't use env files. Environment variables are read
    directly from the OS environment.
    """
    app = Flask(__name__)
    CORS(app)

    app.config.from_mapping(
        ENV=os.getenv("FLASK_ENV", "production"),
        DEBUG=os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes"),
    )

    @app.route("/")
    def index():
        return jsonify({"message": "Hello from backend", "env": app.config.get("ENV")})

    return app


def _main() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    try:
        port = int(os.getenv("PORT", "5000"))
    except (TypeError, ValueError):
        port = 5000
    debug = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")

    app = create_app()
    print(f"Starting Flask app on {host}:{port} (debug={debug})")
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    _main()
