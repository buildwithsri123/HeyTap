import unittest
from unittest.mock import patch

from flask import Response

from backend.app import api_origin, create_app


class DashboardGatewayTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_api_routes_are_forwarded_to_their_owning_module(self):
        self.assertIn(":5001", api_origin("/api/csrf"))
        self.assertIn(":5001", api_origin("/api/trains/search"))
        self.assertIn(":5001", api_origin("/api/bookings"))
        self.assertIn(":5000", api_origin("/api/session"))
        self.assertIn(":5000", api_origin("/api/admin/dashboard"))
        self.assertIsNone(api_origin("/api/unknown"))

    def test_portal_shows_shared_account_entry(self):
        response = self.client.get("/")
        try:
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"HeyTap Travel", response.data)
            self.assertIn(b'id="loginPanel"', response.data)
            self.assertIn(b'id="registerPanel"', response.data)
        finally:
            response.close()

    def test_flight_pages_are_forwarded_under_a_module_prefix(self):
        with patch("backend.app.forward_request", return_value=Response("flight page")) as forward:
            response = self.client.get("/flight/pages/admin/login.html")
        self.assertEqual(response.status_code, 200)
        forward.assert_called_once_with(
            "http://127.0.0.1:5000",
            "/pages/admin/login.html",
            "/flight",
        )


if __name__ == "__main__":
    unittest.main()
