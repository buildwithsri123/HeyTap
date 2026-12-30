import hashlib
import hmac
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend.app import create_app


class SharedAccountTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.patches = [
            patch("backend.storage.json_store.DATA_DIR", root / "data"),
            patch("backend.storage.json_store.USERS_FILE", root / "data" / "users.json"),
            patch("backend.storage.json_store.BACKUP_DIR", root / "backups"),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-session-secret",
            "IDENTITY_SECRET": "test-identity-secret",
        })
        self.client = self.app.test_client()

    def csrf(self, client):
        return client.get("/api/auth/csrf").json["data"]["csrf_token"]

    def test_registration_login_logout_and_booking_gate(self):
        token = self.csrf(self.client)
        credentials = {
            "name": "Taylor Traveler",
            "email": "taylor@example.invalid",
            "password": "SecureRailAndSky2026!",
            "confirm_password": "SecureRailAndSky2026!",
        }
        registered = self.client.post(
            "/api/auth/register",
            json=credentials,
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(registered.status_code, 201, registered.json)
        self.assertNotIn("password_hash", registered.json["data"]["user"])
        self.assertEqual(self.client.get("/api/auth/me").json["data"]["user"]["name"], "Taylor Traveler")

        upstream = SimpleNamespace(
            code=200,
            headers={},
            read=lambda: b"module response",
            close=lambda: None,
        )
        with patch("backend.app._HTTP.open", return_value=upstream) as open_request:
            proxied = self.client.get(
                "/train/",
                headers={"X-HeyTap-User": "f" * 32, "X-HeyTap-Signature": "forged"},
            )
        self.assertEqual(proxied.data, b"module response")
        outbound = open_request.call_args.args[0]
        user_id = registered.json["data"]["user"]["id"]
        timestamp = outbound.get_header("X-heytap-timestamp")
        signature = outbound.get_header("X-heytap-signature")
        expected = hmac.new(
            b"test-identity-secret",
            f"{user_id}.{timestamp}".encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        self.assertEqual(outbound.get_header("X-heytap-user"), user_id)
        self.assertTrue(hmac.compare_digest(signature, expected))

        duplicate = self.client.post(
            "/api/auth/register",
            json={**credentials, "email": "TAYLOR@example.invalid"},
            headers={"X-CSRF-Token": self.csrf(self.client)},
        )
        self.assertEqual(duplicate.status_code, 409)

        dashboard = self.client.get("/")
        try:
            self.assertIn(b"href=\"/flight/\"", dashboard.data)
            self.assertIn(b"href=\"/train/\"", dashboard.data)
            self.assertIn(b'id="username"', dashboard.data)
        finally:
            dashboard.close()

        other_client = self.app.test_client()
        login = other_client.post(
            "/api/auth/login",
            json={"email": credentials["email"], "password": credentials["password"]},
            headers={"X-CSRF-Token": self.csrf(other_client)},
        )
        self.assertEqual(login.status_code, 200, login.json)
        self.assertEqual(other_client.get("/api/auth/me").status_code, 200)

        logout = other_client.post(
            "/api/auth/logout",
            headers={"X-CSRF-Token": self.csrf(other_client)},
        )
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(other_client.get("/api/auth/me").status_code, 401)
        self.assertEqual(other_client.get("/train/").status_code, 302)

    def test_invalid_registration_and_login_require_csrf(self):
        missing_csrf = self.client.post("/api/auth/register", json={})
        self.assertEqual(missing_csrf.status_code, 403)

        invalid = {
            "name": "Taylor Traveler",
            "email": "taylor@example.invalid",
            "password": "short",
            "confirm_password": "different",
        }
        response = self.client.post(
            "/api/auth/register",
            json=invalid,
            headers={"X-CSRF-Token": self.csrf(self.client)},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
