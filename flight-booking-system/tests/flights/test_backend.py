"""Run with python -m unittest discover -s tests/flights -v."""
import csv
import hashlib
import hmac
import io
import re
import secrets
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from unittest.mock import patch

from backend.app import create_app
from backend.storage.json_store import StorageError


def csrf(client):
    return re.search(r'name="csrf-token" content="([^"]+)"', client.get("/").text)[1]


def send(client, url, body, method="POST", token=None, extra_headers=None):
    return client.open("/api/" + url, method=method, json=body,
                       headers={"X-CSRF-Token": token or csrf(client), **(extra_headers or {})})


def quote(f, seat="1A"):
    keys = ["flight_no", "origin_id", "destination_id", "airline_id",
            "cabin_class", "departure_at", "arrival_at"]
    return {**{k: f[k] for k in keys}, "flight_id": f["id"], "seats": [seat],
            "fare": f["base_fare"] + f["taxes"]}


class Flights(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = {"STORAGE_ROOT": tmp.name, "TESTING": True, "LOCAL_SETUP": True}
        self.app = create_app(self.settings)
        self.store = self.app.extensions["flight_store"]
        self.guest = self.app.test_client()
        self.admin = self.app.test_client()
        self.credentials = {"email": "test@example.invalid", "password": secrets.token_urlsafe(20)}
        result = send(self.admin, "admin/setup", self.credentials)
        self.assertEqual(result.status_code, 201, result.text)
        self.flight = self.store.read()["flights"][320]
        self.payload = {"request_id": secrets.token_hex(16), "passengers": [{"name": "Test Person"}],
                        "legs": [quote(self.flight)]}

    def edit(self, values):
        return send(self.admin, "admin/flights/" + self.flight["id"], values, "PATCH")

    def test_access(self):
        for path in ("dashboard", "flights", "airports", "airlines", "bookings", "audit",
                     "bookings/HT85231", "export/flights.csv", "export/booking_history.csv"):
            self.assertEqual(self.guest.get("/api/admin/" + path).status_code, 401)
        self.assertEqual(self.guest.get("/pages/admin/dashboard.html").status_code, 302)
        self.assertEqual(self.guest.get("/backend/storage/data/auth.json").status_code, 404)
        self.assertEqual(send(self.guest, "admin/airlines", {}).status_code, 401)
        self.assertEqual(send(self.guest, "admin/setup", self.credentials).status_code, 403)
        self.assertEqual(self.admin.post("/api/admin/airlines", json={}).status_code, 403)
        self.assertEqual(self.guest.post("/api/flight-bookings", json=self.payload).status_code, 403)
        self.assertEqual(self.admin.get("/api/admin/dashboard").status_code, 200)
        self.assertNotIn(self.credentials["password"], self.store.private.read_text())
        cookie = self.admin.get_cookie("heytap_flights").value
        self.assertEqual(send(self.admin, "admin/logout", {}).status_code, 200)
        self.admin.set_cookie("heytap_flights", cookie)
        self.assertEqual(self.admin.get("/api/admin/dashboard").status_code, 401)
        self.assertEqual(send(self.admin, "admin/login", self.credentials).status_code, 200)
        with patch("backend.middleware.auth.time", return_value=9999999999):
            self.assertEqual(self.admin.get("/api/admin/dashboard").status_code, 401)

    def test_rate_limit(self):
        for _ in range(5):
            result = send(self.guest, "admin/login", {**self.credentials, "password": "incorrect"})
            self.assertEqual(result.status_code, 401)
        self.assertEqual(send(self.guest, "admin/login", self.credentials).status_code, 429)

    def test_directory_and_rules(self):
        for path, item in (("airports", {"iata": "tst", "name": "Test", "timezone": "Asia/Kolkata",
                                        "city": "Test", "country": "India"}),
                           ("airlines", {"code": "ZZ", "name": "Test"})):
            result = send(self.admin, "admin/" + path, item)
            self.assertEqual(result.status_code, 201)
            self.assertEqual(send(self.admin, "admin/" + path, item).status_code, 409)
            record = result.json["data"]["id"]
            self.assertEqual(send(self.admin, f"admin/{path}/{record}", {"active": False}, "PATCH").status_code, 200)
        for changes in ({"taxes": -1}, {"base_fare": 0.5}, {"total_seats": True},
                        {"booked_seats": 1}, {"arrival_at": "2026-02-03T08:00:00"},
                        {"destination_id": self.flight["origin_id"]},
                        {"departure_at": "2031-01-01T12:30:00+04:00",
                         "arrival_at": "2031-01-01T13:00:00+05:30"}):
            self.assertEqual(self.edit(changes).status_code, 400)
        self.assertEqual(self.edit({"status": "cancelled"}).status_code, 200)
        self.assertEqual(send(self.guest, "flight-bookings", self.payload).status_code, 409)

    def test_tampering_and_round_trip_rollback(self):
        for key, value in (("fare", 0), ("seats", ["88X"]), ("flight_no", "OTHER")):
            data = deepcopy(self.payload)
            data["legs"][0][key] = value
            self.assertEqual(send(self.guest, "flight-bookings", data).status_code, 409)
        self.payload["legs"].append(quote(self.flight, "1B"))
        self.assertEqual(send(self.guest, "flight-bookings", self.payload).status_code, 400)
        self.assertEqual(self.guest.get("/api/flight-bookings").json["data"], [])
        self.assertEqual(self.store.read()["flights"][320]["booked_seats"], 0)

    def test_race_last_seat(self):
        self.assertEqual(self.edit({"total_seats": 1}).status_code, 200)
        clients = [self.app.test_client(), self.app.test_client()]
        tokens = [csrf(c) for c in clients]

        def book(i):
            return send(clients[i], "flight-bookings", self.payload, token=tokens[i]).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(book, [0, 1])), [201, 409])
        self.assertEqual(self.store.read()["flights"][320]["booked_seats"], 1)
        self.assertEqual(self.edit({"total_seats": 0}).status_code, 409)

    def test_multi_city_all_or_nothing(self):
        flights = self.store.read()["flights"]
        legs = []
        for start, origin, dest in [(240, "DEL", "BOM"), (480, "BOM", "GOI"),
                                    (720, "GOI", "BLR"), (960, "BLR", "DEL")]:
            f = next(r for r in flights[start:] if r["origin_id"] == origin and r["destination_id"] == dest)
            legs.append(quote(f))
        payload = {**self.payload, "trip_type": "multi_city", "legs": legs}
        for invalid in (legs[:1], legs[:1]+legs[2:], legs+[legs[0]], legs[::-1]):
            result = send(self.guest, "flight-bookings", {**payload, "legs": invalid})
            self.assertEqual(result.status_code, 400)
        self.assertEqual(self.guest.get("/api/flight-bookings").json["data"], [])
        result = send(self.guest, "flight-bookings", payload)
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual([b["leg_index"] for b in result.json["data"]], list(range(4)))
        send(self.guest, "flight-bookings", payload)
        self.assertEqual(len(self.guest.get("/api/flight-bookings").json["data"]), 4)

    def test_watch_baseline_and_ownership(self):
        from backend.models.flights.records import instant, zone
        f = self.flight
        airport = next(a for a in self.store.read()["airports"] if a["id"] == f["origin_id"])
        date = instant(f["departure_at"]).astimezone(zone(airport["timezone"])).date().isoformat()
        query = {"from": f["origin_id"], "to": f["destination_id"], "date": date,
                 "count": 1, "cabin": f["cabin_class"]}
        self.assertEqual(send(self.guest, "fare-watches", {**query, "baseline": 1}).status_code, 400)
        watch = send(self.guest, "fare-watches", query).json["data"]
        self.assertGreater(watch["baseline"], 0)
        self.assertEqual(self.edit({"base_fare": 100, "taxes": 0}).status_code, 200)
        self.assertEqual(send(self.guest, "fare-watches", query).json["data"], watch)
        self.assertEqual(self.guest.get("/api/flights").json["data"]["watches"], [watch])
        other = self.app.test_client()
        endpoint = "fare-watches/" + watch["id"]
        self.assertEqual(other.get("/api/flights").json["data"]["watches"], [])
        self.assertEqual(send(other, endpoint, {}, "DELETE").status_code, 404)
        self.assertEqual(send(self.guest, endpoint, {}, "DELETE").status_code, 200)
        self.assertEqual(self.guest.get("/api/flights").json["data"]["watches"], [])

    def test_retry_restart_isolation_cancel_and_export(self):
        first = send(self.guest, "flight-bookings", self.payload)
        self.assertEqual(first.status_code, 201, first.text)
        ref = first.json["data"][0]["reference"]
        second = send(self.guest, "flight-bookings", self.payload)
        self.assertEqual(first.json, second.json)
        self.assertEqual(self.store.read()["flights"][320]["booked_seats"], 1)
        self.assertTrue((self.store.backups / "previous.json").exists())
        endpoint = f"flight-bookings/{ref}/cancel"
        values = {"reason": "=test"}
        other = self.app.test_client()
        self.assertNotIn("Test Person", other.get("/api/flights").text)
        self.assertEqual(send(other, endpoint, values, "PATCH").status_code, 404)
        app = create_app(self.settings)
        guest = app.test_client()
        guest.set_cookie("heytap_flights", self.guest.get_cookie("heytap_flights").value)
        self.assertEqual(len(guest.get("/api/flight-bookings").json["data"]), 1)
        self.assertEqual(send(guest, endpoint, {"reason": "  "}, "PATCH").status_code, 400)
        self.assertEqual(send(guest, endpoint, values, "PATCH").status_code, 200)
        self.assertEqual(send(guest, endpoint, values, "PATCH").status_code, 409)
        snapshot = self.store.read()
        self.assertEqual(snapshot["flights"][320]["booked_seats"], 0)
        self.assertEqual(snapshot["audit"][0]["changes"]["old"]["status"], "confirmed")
        self.assertEqual(snapshot["audit"][0]["changes"]["new"]["status"], "cancelled")
        for name, count in [("bookings", 2), ("booking_history", 4)]:
            response = self.admin.get(f"/api/admin/export/{name}.csv?q={ref}&status=cancelled")
            self.assertEqual(response.status_code, 200)
            rows = list(csv.reader(io.StringIO(response.data.decode("utf-8-sig"))))
            self.assertEqual(len(rows), count)
            self.assertNotIn("user_id", rows[0])
            self.assertNotIn("request_hash", rows[0])
        self.assertEqual(rows[-1][-1], "'=test")

    def test_admin_transitions_and_exports(self):
        b = next(r for r in self.store.read()["bookings"] if r["status"] == "pending")
        path = "admin/bookings/" + b["id"] + "/status"
        self.assertEqual(send(self.admin, path, {"status": "failed"}, "PATCH").status_code, 400)
        self.assertEqual(send(self.admin, path, {"status": "failed", "reason": "Expired"}, "PATCH").status_code, 200)
        self.assertEqual(send(self.admin, path, {"status": "confirmed"}, "PATCH").status_code, 409)
        result = self.admin.get("/api/admin/export/flights.csv?origin_id=DEL&destination_id=BOM")
        rows = list(csv.DictReader(io.StringIO(result.data.decode("utf-8-sig"))))
        self.assertTrue(rows)
        self.assertTrue(all(r["origin"] == "DEL" and r["destination"] == "BOM" for r in rows))

    def test_recovery_and_corruption_guard(self):
        with patch.object(self.store, "_publish", side_effect=OSError("interrupt")):
            with self.assertRaises(OSError):
                self.store.write(lambda db: db["flights"][0].update(status="cancelled"))
        self.assertEqual(self.store.read()["flights"][0]["status"], "cancelled")
        self.assertFalse(self.store.journal.exists())
        (self.store.data / "flights.json").write_text("[]")
        with self.assertRaises(StorageError):
            self.store.read()

    def test_shared_accounts_are_required_and_isolated(self):
        secret = "test-shared-secret"
        self.app.config.update(REQUIRE_SHARED_AUTH=True, HEYTAP_IDENTITY_SECRET=secret)

        def assertion(user_id):
            timestamp = str(int(time.time()))
            signature = hmac.new(
                secret.encode("ascii"),
                f"{user_id}.{timestamp}".encode("ascii"),
                hashlib.sha256,
            ).hexdigest()
            return {
                "X-HeyTap-User": user_id,
                "X-HeyTap-Timestamp": timestamp,
                "X-HeyTap-Signature": signature,
            }

        self.assertEqual(self.guest.get("/api/flights").status_code, 401)
        alice = "a" * 32
        bob = "b" * 32
        alice_headers = assertion(alice)
        page = self.guest.get("/", headers=alice_headers)
        token = re.search(r'name="csrf-token" content="([^"]+)"', page.text)[1]
        booked = send(
            self.guest,
            "flight-bookings",
            self.payload,
            token=token,
            extra_headers=alice_headers,
        )
        self.assertEqual(booked.status_code, 201)
        self.assertEqual(
            self.guest.get("/api/flight-bookings", headers=assertion(bob)).json["data"],
            [],
        )
        self.assertEqual(
            len(self.guest.get("/api/flight-bookings", headers=assertion(alice)).json["data"]),
            1,
        )
        self.assertEqual(self.admin.get("/api/admin/dashboard").status_code, 200)
