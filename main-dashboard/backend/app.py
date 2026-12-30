import os
import hmac
import hashlib
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from pathlib import Path
from datetime import timedelta

from flask import Flask, Response, current_app, jsonify, redirect, request, send_from_directory, session
from backend.auth import auth
from backend.storage.json_store import DATA_DIR, load_or_create_secret

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
TRAIN_ORIGIN = os.environ.get("HEYTap_TRAIN_ORIGIN", "http://127.0.0.1:5001").rstrip("/")
FLIGHT_ORIGIN = os.environ.get("HEYTap_FLIGHT_ORIGIN", "http://127.0.0.1:5000").rstrip("/")
HTTP_METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")
HOP_BY_HOP_HEADERS = {
    "connection", "content-length", "keep-alive", "proxy-authenticate",
    "proxy-authorization", "te", "trailers", "transfer-encoding", "upgrade",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


_HTTP = build_opener(NoRedirect())


def api_origin(path):
    if path == "/api/csrf" or path == "/api/stations":
        return TRAIN_ORIGIN
    if any(path == prefix or path.startswith(prefix + "/") for prefix in (
        "/api/trains", "/api/bookings", "/api/exports"
    )):
        return TRAIN_ORIGIN
    if any(path == prefix or path.startswith(prefix + "/") for prefix in (
        "/api/session", "/api/flights", "/api/flight-bookings",
        "/api/fare-watches", "/api/admin"
    )):
        return FLIGHT_ORIGIN
    return None


def make_identity_headers(user_id, secret, issued_at=None):
    timestamp = str(issued_at if issued_at is not None else int(time.time()))
    message = f"{user_id}.{timestamp}".encode("ascii")
    signature = hmac.new(secret.encode("ascii"), message, hashlib.sha256).hexdigest()
    return {
        "X-HeyTap-User": user_id,
        "X-HeyTap-Timestamp": timestamp,
        "X-HeyTap-Signature": signature,
    }


def forward_request(origin, path, module_prefix):
    target = origin + path
    if request.query_string:
        target += "?" + request.query_string.decode("ascii")
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() in {
            "accept", "accept-language", "content-type", "cookie",
            "origin", "referer", "user-agent", "x-csrf-token",
        }
    }
    user_id = session.get("user_id")
    if user_id:
        headers.update(make_identity_headers(user_id, current_app.config["IDENTITY_SECRET"]))
    body = request.get_data() if request.method not in ("GET", "HEAD") else None
    outgoing = Request(target, data=body, headers=headers, method=request.method)
    try:
        upstream = _HTTP.open(outgoing, timeout=30)
    except HTTPError as error:
        upstream = error
    except (OSError, TimeoutError, URLError) as error:
        current_app.logger.warning("Unable to reach booking module at %s: %s", origin, error)
        response = jsonify({
            "success": False,
            "error": {
                "code": "MODULE_UNAVAILABLE",
                "message": "The requested booking module is not available. Start the dashboard launcher again.",
            },
        })
        response.status_code = 502
        return response

    try:
        content = upstream.read()
        status = upstream.code
        response_headers = []
        for key, value in upstream.headers.items():
            lowered = key.lower()
            if lowered in HOP_BY_HOP_HEADERS:
                continue
            if lowered == "location" and value.startswith("/") and not value.startswith("/api/"):
                value = module_prefix + value
            response_headers.append((key, value))
    finally:
        upstream.close()

    return Response(content, status=status, headers=response_headers)


def create_app(settings=None):
    app = Flask(__name__, static_folder=None)
    app.config.update(
        MAX_CONTENT_LENGTH=256 * 1024,
        SESSION_COOKIE_NAME="heytap_portal",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("HEYTap_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        SESSION_REFRESH_EACH_REQUEST=False,
    )
    app.config.update(settings or {})
    app.secret_key = (
        app.config.get("SECRET_KEY")
        or os.environ.get("HEYTap_DASHBOARD_SECRET")
        or load_or_create_secret(DATA_DIR / "session.key")
    )
    app.config["IDENTITY_SECRET"] = (
        app.config.get("IDENTITY_SECRET")
        or os.environ.get("HEYTap_IDENTITY_SECRET")
        or load_or_create_secret(DATA_DIR / "identity.key")
    )
    app.register_blueprint(auth)

    @app.before_request
    def require_portal_user():
        path = request.path
        public_paths = {
            "/", "/index.html", "/health", "/dashboard.css", "/auth.js",
            "/dashboard.js", "/api/session",
        }
        public_prefixes = (
            "/api/auth/",
            "/api/admin/",
            "/flight/pages/admin/",
            "/flight/css/",
            "/flight/js/",
            "/flight/assets/",
            "/css/",
            "/js/",
            "/assets/",
            "/pages/",
        )
        if path in public_paths or path.startswith(public_prefixes):
            return None
        if path.startswith(("/train", "/flight")) and not session.get("user_id"):
            return redirect("/")
        if path.startswith("/api/") and not session.get("user_id"):
            return jsonify({
                "success": False,
                "error": {"code": "AUTH_REQUIRED", "message": "Sign in to continue."},
            }), 401
        return None

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "connect-src 'self' https://fonts.googleapis.com https://fonts.gstatic.com; "
            "object-src 'none'; base-uri 'self'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    @app.get("/index.html")
    def dashboard():
        page = "dashboard.html" if session.get("user_id") else "index.html"
        return send_from_directory(FRONTEND_DIR, page)

    @app.get("/health")
    def health():
        return {"ok": True, "service": "heytap-dashboard"}

    @app.get("/dashboard.css")
    def dashboard_styles():
        return send_from_directory(FRONTEND_DIR, "dashboard.css")

    @app.get("/auth.js")
    def authentication_script():
        return send_from_directory(FRONTEND_DIR, "auth.js")

    @app.get("/dashboard.js")
    def dashboard_script():
        return send_from_directory(FRONTEND_DIR, "dashboard.js")

    @app.get("/train")
    def train_home_redirect():
        return redirect("/train/")

    @app.route("/train/", defaults={"path": ""}, methods=HTTP_METHODS)
    @app.route("/train/<path:path>", methods=HTTP_METHODS)
    def train_module(path):
        child_path = "/" + path if path else "/"
        return forward_request(TRAIN_ORIGIN, child_path, "/train")

    @app.get("/flight")
    def flight_home_redirect():
        return redirect("/flight/")

    @app.route("/flight/", defaults={"path": ""}, methods=HTTP_METHODS)
    @app.route("/flight/<path:path>", methods=HTTP_METHODS)
    def flight_module(path):
        child_path = "/" + path if path else "/"
        return forward_request(FLIGHT_ORIGIN, child_path, "/flight")

    @app.route("/api/<path:path>", methods=HTTP_METHODS)
    def api_proxy(path):
        api_path = "/api/" + path
        origin = api_origin(api_path)
        if not origin:
            return jsonify({
                "success": False,
                "error": {"code": "NOT_FOUND", "message": "API endpoint was not found."},
            }), 404
        return forward_request(origin, api_path, "/flight" if origin == FLIGHT_ORIGIN else "/train")

    @app.route("/<folder>/<path:name>", methods=HTTP_METHODS)
    def train_static(folder, name):
        if folder not in {"assets", "css", "js", "pages"}:
            return jsonify({"error": "Not found"}), 404
        return forward_request(TRAIN_ORIGIN, f"/{folder}/{name}", "/train")

    return app


app = create_app()
