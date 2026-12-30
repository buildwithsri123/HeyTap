import hashlib
import hmac
import json
import tempfile
import time
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from backend.app import create_app
from backend.config import DATA_DIR as SOURCE_DATA_DIR
from backend.models.validation import departure_has_passed


class TrainBookingApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.data_dir = Path(self.temporary.name)
        for name in ("stations.json", "trains.json"):
            (self.data_dir / name).write_text(
                (SOURCE_DATA_DIR / name).read_text(encoding="utf-8"),
                encoding="utf-8",
            )
        (self.data_dir / "bookings.json").write_text("[]", encoding="utf-8")
        (self.data_dir / "users.json").write_text("[]", encoding="utf-8")

        patches = [
            patch("backend.app.DATA_DIR", self.data_dir),
            patch("backend.routes.trains.DATA_DIR", self.data_dir),
            patch("backend.routes.bookings.DATA_DIR", self.data_dir),
            patch("backend.routes.exports.DATA_DIR", self.data_dir),
        ]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        csrf = self.client.get("/api/csrf").get_json()
        self.headers = {"X-CSRF-Token": csrf["data"]["csrf_token"]}
        self.journey_date = (date.today() + timedelta(days=1)).isoformat()

    def booking_payload(self, request_id=None):
        return {
            "train_id": "TRN-12001",
            "journey_date": self.journey_date,
            "selected_class": "Chair Car",
            "request_id": request_id or str(uuid4()),
            "passengers": [{
                "name": "Demo Passenger",
                "age": 31,
                "gender": "Other",
                "berth_preference": "No Preference",
            }],
        }

    def identity_headers(self, user_id):
        timestamp = str(int(time.time()))
        message = f"{user_id}.{timestamp}".encode("ascii")
        signature = hmac.new(b"test-shared-secret", message, hashlib.sha256).hexdigest()
        return {
            "X-HeyTap-User": user_id,
            "X-HeyTap-Timestamp": timestamp,
            "X-HeyTap-Signature": signature,
        }

    def test_booking_retry_is_idempotent_and_capacity_is_updated(self):
        payload = self.booking_payload()
        first = self.client.post("/api/bookings", json=payload, headers=self.headers)
        second = self.client.post("/api/bookings", json=payload, headers=self.headers)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json["data"]["reference"], second.json["data"]["reference"])
        self.assertNotIn("request_id", first.json["data"])

        search = self.client.get(
            "/api/trains/search",
            query_string={
                "origin": "NDLS",
                "destination": "JP",
                "journey_date": self.journey_date,
                "travel_class": "Chair Car",
            },
        )
        option = search.json["data"]["trains"][0]["classes"][0]
        self.assertEqual(option["seats_available"], 41)

    def test_request_id_cannot_be_reused_for_different_passengers(self):
        request_id = str(uuid4())
        first = self.client.post(
            "/api/bookings",
            json=self.booking_payload(request_id),
            headers=self.headers,
        )
        changed = self.booking_payload(request_id)
        changed["passengers"][0]["name"] = "Different Passenger"
        second = self.client.post("/api/bookings", json=changed, headers=self.headers)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 409)

    def test_aliases_that_resolve_to_the_same_station_are_rejected(self):
        response = self.client.get(
            "/api/trains/search",
            query_string={
                "origin": "NDLS",
                "destination": "New Delhi",
                "journey_date": self.journey_date,
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_departure_cutoff_uses_the_selected_local_service_time(self):
        service_date = date(2026, 12, 30)
        departure = "06:05"
        self.assertFalse(departure_has_passed(
            service_date.isoformat(), departure, datetime(2026, 12, 30, 6, 4)
        ))
        self.assertTrue(departure_has_passed(
            service_date.isoformat(), departure, datetime(2026, 12, 30, 6, 5)
        ))

    def test_guest_sessions_cannot_read_or_cancel_each_others_bookings(self):
        response = self.client.post(
            "/api/bookings", json=self.booking_payload(), headers=self.headers
        )
        booking_id = response.json["data"]["id"]
        other = self.app.test_client()
        other.get("/api/csrf")

        self.assertEqual(other.get("/api/bookings").json["data"], [])
        token = other.get("/api/csrf").json["data"]["csrf_token"]
        denied = other.post(
            f"/api/bookings/{booking_id}/cancel",
            json={"reason": "not mine"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(denied.status_code, 404)

    def test_search_rejects_past_dates_and_sold_out_classes(self):
        past = self.client.get(
            "/api/trains/search",
            query_string={
                "origin": "NDLS",
                "destination": "JP",
                "journey_date": (date.today() - timedelta(days=1)).isoformat(),
            },
        )
        self.assertEqual(past.status_code, 400)

        train_path = self.data_dir / "trains.json"
        trains = json.loads(train_path.read_text(encoding="utf-8"))
        trains[0]["classes"][1]["availability"] = "Available 0"
        train_path.write_text(json.dumps(trains), encoding="utf-8")
        sold_out = self.client.get(
            "/api/trains/search",
            query_string={
                "origin": "NDLS",
                "destination": "JP",
                "journey_date": self.journey_date,
                "travel_class": "Chair Car",
            },
        )
        self.assertEqual(sold_out.json["data"]["trains"][0]["classes"][0]["seats_available"], 0)

    def test_shared_accounts_are_required_and_isolated(self):
        self.app.config.update(
            REQUIRE_SHARED_AUTH=True,
            IDENTITY_SECRET="test-shared-secret",
        )
        self.assertEqual(self.client.get("/api/stations").status_code, 401)

        alice = "a" * 32
        bob = "b" * 32
        alice_headers = self.identity_headers(alice)
        token = self.client.get("/api/csrf", headers=alice_headers).json["data"]["csrf_token"]
        booking = self.client.post(
            "/api/bookings",
            json=self.booking_payload(),
            headers={**alice_headers, "X-CSRF-Token": token},
        )
        self.assertEqual(booking.status_code, 201)
        self.assertEqual(
            self.client.get("/api/bookings", headers=self.identity_headers(bob)).json["data"],
            [],
        )
        self.assertEqual(
            len(self.client.get("/api/bookings", headers=self.identity_headers(alice)).json["data"]),
            1,
        )

        invalid = self.identity_headers(alice)
        invalid["X-HeyTap-Signature"] = "\N{SNOWMAN}"
        self.assertEqual(self.client.get("/api/stations", headers=invalid).status_code, 401)


if __name__ == "__main__":
    unittest.main()
