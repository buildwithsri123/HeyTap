import hashlib
import hmac
import re
import secrets
import threading
import time
import unicodedata
from datetime import datetime, timezone
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request, session

from backend.storage.json_store import read_users, update_users

auth = Blueprint("portal_auth", __name__, url_prefix="/api/auth")
_RATE_LOCK = threading.Lock()
_RECENT_ATTEMPTS = {}
_DUMMY_SALT = "7f2a4e8d0b1c3f5a6e9d2c4b8a0f1e3d"
_DUMMY_HASH = "0" * 64


def _rate_limit_key():
    return request.remote_addr or "unknown"


def _check_rate_limit():
    now = time.monotonic()
    key = _rate_limit_key()
    with _RATE_LOCK:
        recent = [item for item in _RECENT_ATTEMPTS.get(key, []) if now - item < 300]
        if len(recent) >= 5:
            return False
        recent.append(now)
        _RECENT_ATTEMPTS[key] = recent
    return True


def _clear_rate_limit():
    with _RATE_LOCK:
        _RECENT_ATTEMPTS.pop(_rate_limit_key(), None)


def _error(code, message, status, fields=None):
    error = {"code": code, "message": message}
    if fields:
        error["fields"] = fields
    return jsonify({"success": False, "error": error}), status


def _clean_name(value):
    if not isinstance(value, str):
        return None
    name = " ".join(value.split())
    if not 2 <= len(name) <= 80 or not name[0].isalpha():
        return None
    if any(unicodedata.category(char)[0] not in "LM" and char not in " .’'-" for char in name):
        return None
    return name


def _clean_email(value):
    if not isinstance(value, str):
        return None
    email = value.strip().casefold()
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return None
    return email


def _password_hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 600_000
    ).hex()


def _public_user(user):
    return {"id": user["id"], "name": user["name"], "email": user["email"]}


def _start_session(user):
    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    session["auth_csrf"] = secrets.token_urlsafe(32)


@auth.before_request
def protect_auth_writes():
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        supplied = request.headers.get("X-CSRF-Token", "")
        expected = session.get("auth_csrf", "")
        if not supplied or not supplied.isascii() or not hmac.compare_digest(supplied, expected):
            return _error("CSRF_ERROR", "Refresh the page and try again.", 403)


@auth.get("/csrf")
def csrf_token():
    if "auth_csrf" not in session:
        session["auth_csrf"] = secrets.token_urlsafe(32)
    return jsonify({"success": True, "data": {"csrf_token": session["auth_csrf"]}})


@auth.post("/register")
def register():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error("VALIDATION_ERROR", "Enter your registration details.", 400)
    name = _clean_name(payload.get("name"))
    email = _clean_email(payload.get("email"))
    password = payload.get("password")
    confirmation = payload.get("confirm_password")
    errors = {}
    if not name:
        errors["name"] = "Enter a valid name (2 to 80 characters)."
    if not email:
        errors["email"] = "Enter a valid email address."
    if not isinstance(password, str) or not 12 <= len(password) <= 256:
        errors["password"] = "Use a password between 12 and 256 characters."
    if password != confirmation:
        errors["confirm_password"] = "Passwords do not match."
    if errors:
        return _error("VALIDATION_ERROR", "Check the registration details.", 400, errors)
    if not _check_rate_limit():
        return _error("RATE_LIMITED", "Too many attempts. Try again in five minutes.", 429)

    salt = secrets.token_hex(16)
    user = {
        "id": uuid4().hex,
        "name": name,
        "email": email,
        "salt": salt,
        "password_hash": _password_hash(password, salt),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    def add_user(users):
        if any(existing["email"] == email for existing in users):
            return ("duplicate", None), False
        users.append(user)
        return ("created", user), True

    try:
        result, created_user = update_users(add_user)
    except (OSError, ValueError):
        current_app.logger.exception("Unable to persist a new user account")
        return _error("STORAGE_ERROR", "Account registration could not be saved.", 503)
    if result == "duplicate":
        return _error("EMAIL_EXISTS", "An account with this email already exists.", 409, {"email": "Use another email or sign in."})

    _clear_rate_limit()
    _start_session(created_user)
    return jsonify({"success": True, "data": {"user": _public_user(created_user)}}), 201


@auth.post("/login")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error("VALIDATION_ERROR", "Enter your email and password.", 400)
    email = _clean_email(payload.get("email"))
    password = payload.get("password")
    if not email or not isinstance(password, str) or not 1 <= len(password) <= 256:
        return _error("VALIDATION_ERROR", "Enter a valid email and password.", 400)
    if not _check_rate_limit():
        return _error("RATE_LIMITED", "Too many attempts. Try again in five minutes.", 429)

    try:
        user = next((item for item in read_users() if item["email"] == email), None)
    except (OSError, ValueError):
        current_app.logger.exception("Unable to read user accounts")
        return _error("STORAGE_ERROR", "Sign-in is temporarily unavailable.", 503)
    salt = user["salt"] if user else _DUMMY_SALT
    expected_hash = user["password_hash"] if user else _DUMMY_HASH
    valid = hmac.compare_digest(_password_hash(password, salt), expected_hash)
    if not user or not valid:
        return _error("INVALID_CREDENTIALS", "Email or password is incorrect.", 401)

    _clear_rate_limit()
    _start_session(user)
    return jsonify({"success": True, "data": {"user": _public_user(user)}})


@auth.get("/me")
def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return _error("AUTH_REQUIRED", "Sign in to continue.", 401)
    try:
        user = next((item for item in read_users() if item["id"] == user_id), None)
    except (OSError, ValueError):
        current_app.logger.exception("Unable to read the signed-in user")
        return _error("STORAGE_ERROR", "Your account is temporarily unavailable.", 503)
    if not user:
        session.clear()
        return _error("AUTH_REQUIRED", "Sign in to continue.", 401)
    return jsonify({"success": True, "data": {"user": _public_user(user)}})


@auth.post("/logout")
def logout():
    session.clear()
    return jsonify({"success": True, "data": {}})
