from pathlib import Path

from flask import Flask, request, session, jsonify, send_from_directory
import secrets

from backend.config import SECRET_KEY, DATA_DIR, IDENTITY_SECRET, REQUIRE_SHARED_AUTH
from backend.routes.trains import trains_bp
from backend.routes.bookings import bookings_bp
from backend.routes.exports import exports_bp
from backend.storage.json_store import load_json
from backend.utils.security import verify_shared_identity

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"

def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=SECRET_KEY,
        IDENTITY_SECRET=IDENTITY_SECRET,
        REQUIRE_SHARED_AUTH=REQUIRE_SHARED_AUTH,
        MAX_CONTENT_LENGTH=256 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False
    )

    for required in ("stations.json", "trains.json", "users.json", "bookings.json"):
        load_json(DATA_DIR / required, [] if required != "stations.json" and required != "trains.json" else [])

    app.register_blueprint(trains_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(exports_bp)

    @app.before_request
    def bind_shared_account():
        if request.path == "/api/internal/shared-auth":
            return None
        if request.path.startswith(("/assets/", "/css/", "/js/", "/pages/")):
            return None
        user_id = verify_shared_identity(request.headers, app.config["IDENTITY_SECRET"])
        if user_id:
            guest_id = f"user-{user_id}"
            if session.get("guest_id") != guest_id:
                session["guest_id"] = guest_id
                session.pop("csrf_token", None)
            return None
        if app.config["REQUIRE_SHARED_AUTH"]:
            return jsonify({
                "success": False,
                "error": {"code": "AUTH_REQUIRED", "message": "Sign in to use Train booking."},
            }), 401
        return None

    @app.get("/api/csrf")
    def csrf():
        token = session.get("csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["csrf_token"] = token
        return jsonify({"success": True, "data": {"csrf_token": token}})

    @app.get("/api/internal/shared-auth")
    def shared_auth_status():
        return jsonify({"shared_auth": app.config["REQUIRE_SHARED_AUTH"]})

    @app.before_request
    def protect_state_changes():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"} or not request.path.startswith("/api/"):
            return None
        supplied = request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")
        if not expected or not supplied or supplied != expected:
            return jsonify({"success": False, "error": {"code": "CSRF_ERROR", "message": "A valid security token is required."}}), 403
        return None

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/pages/<path:filename>")
    def pages(filename):
        return send_from_directory(FRONTEND_DIR / "pages", filename)

    @app.get("/assets/<path:filename>")
    def assets(filename):
        return send_from_directory(FRONTEND_DIR / "assets", filename)

    @app.get("/css/<path:filename>")
    def css(filename):
        return send_from_directory(FRONTEND_DIR / "css", filename)

    @app.get("/js/<path:filename>")
    def js(filename):
        return send_from_directory(FRONTEND_DIR / "js", filename)

    @app.errorhandler(413)
    def request_too_large(_error):
        return jsonify({"success": False, "error": {"code": "REQUEST_TOO_LARGE", "message": "The request is too large."}}), 413

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
