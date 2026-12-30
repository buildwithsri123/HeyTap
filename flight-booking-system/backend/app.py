"""Run from the module root with python -m backend.app."""
import json
from flask import Flask, redirect, request, send_from_directory
from werkzeug.exceptions import HTTPException

from .config import Config, FRONTEND
from .middleware.auth import Attempts, can_setup, check_csrf, csrf, is_admin
from .models.flights.records import Problem, require
from .routes.admin.flights.api import admin
from .routes.flights import customer
from .services.flights.seed import seed
from .storage.json_store import Store, StorageError


def create_app(settings=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    app.config.update(settings or {})
    store = Store(app.config["STORAGE_ROOT"])
    app.secret_key = store.initialize(seed)
    app.extensions["flight_store"] = store
    app.extensions["login_attempts"] = Attempts()
    app.register_blueprint(admin)
    app.register_blueprint(customer)

    @app.before_request
    def protect_writes():
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            check_csrf()

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'self'")
        response.headers["Referrer-Policy"] = "same-origin"
        if request.endpoint != "assets":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(Exception)
    def handle_error(error):
        if isinstance(error, Problem):
            code, status, message = error.code, error.status, str(error)
        elif isinstance(error, (StorageError, OSError, json.JSONDecodeError)):
            app.logger.exception("Flight storage unavailable")
            code, status, message = "storage", 503, "Storage unavailable. Check the server log."
        elif isinstance(error, HTTPException):
            code, status, message = error.name, error.code, error.description
        else:
            app.logger.exception("Unexpected flight service failure")
            code, status, message = "internal", 500, "Unable to complete the request."
        return {"ok": False, "error": {"code": code, "message": message}}, status

    def page(path, setup=False):
        source = (FRONTEND / path).read_text(encoding="utf-8")
        meta = ('<meta name="flight-mode" content="api">\n'
                f'<meta name="csrf-token" content="{csrf()}">')
        if setup:
            meta += '<meta name="admin-setup" content="local">'
        return source.replace("</head>", meta + "\n</head>")

    @app.get("/")
    @app.get("/index.html")
    def home():
        return page("index.html")

    @app.get("/api/session")
    def session_token():
        return {"ok": True, "data": {"csrf_token": csrf()}}

    @app.get("/api/internal/shared-auth")
    def shared_auth_status():
        return {"ok": True, "data": {"shared_auth": app.config["REQUIRE_SHARED_AUTH"]}}

    @app.get("/pages/admin/login.html")
    def sign_in():
        return page("pages/admin/login.html", can_setup())

    @app.get("/pages/admin/<path:name>")
    def admin_page(name):
        require(name in ("dashboard.html", "flights/airports.html", "flights/airlines.html",
                         "flights/flights.html", "flights/bookings.html", "flights/audit.html"),
                "Page not found.", 404)
        if not is_admin():
            return redirect("/pages/admin/login.html")
        return page("pages/admin/" + name)

    @app.get("/<folder>/<path:name>")
    def assets(folder, name):
        require(folder in ("css", "assets", "js"), "File not found.", 404)
        return send_from_directory(FRONTEND / folder, name)

    return app


if __name__ == "__main__":
    create_app({"LOCAL_SETUP": True}).run(host="127.0.0.1", port=5000, debug=False)
