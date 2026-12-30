from flask import Blueprint, jsonify, request, session
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import re
import secrets
from uuid import uuid4

from backend.config import DATA_DIR
from backend.storage.json_store import load_json, update_json
from backend.models.validation import departure_has_passed, validate_booking

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")

def require_user():
    user_id = session.get("guest_id")
    if not user_id:
        user_id = secrets.token_urlsafe(24)
        session["guest_id"] = user_id
    return user_id

def public_booking(booking):
    return {key: value for key, value in booking.items() if key not in {"request_hash", "request_id"}}

def inventory_count(value):
    match = re.fullmatch(r"Available\s+(\d+)", str(value), re.IGNORECASE)
    return int(match.group(1)) if match else 0

@bookings_bp.post("")
def create_booking():
    payload = request.get_json(silent=True)
    errors = validate_booking(payload)
    if errors:
        return jsonify({"success": False, "error": {"code": "VALIDATION_ERROR", "message": "Check the booking details.", "fields": errors}}), 400

    user_id = require_user()
    trains = load_json(DATA_DIR / "trains.json", [])
    train = next((item for item in trains if item["id"] == payload["train_id"]), None)
    if not train:
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Selected train was not found."}}), 404
    selected_class = next((item for item in train["classes"] if item["name"] == payload["selected_class"]), None)
    if not selected_class:
        return jsonify({"success": False, "error": {"code": "INVALID_CLASS", "message": "Selected class is not available.", "fields": {"selected_class": "Choose an available class."}}}), 400
    journey_date = date.fromisoformat(payload["journey_date"])
    if journey_date.strftime("%a") not in train["operating_days"]:
        return jsonify({"success": False, "error": {"code": "TRAIN_NOT_RUNNING", "message": "This train does not operate on the selected date."}}), 409
    if departure_has_passed(payload["journey_date"], train["departure"]):
        return jsonify({"success": False, "error": {"code": "DEPARTURE_PASSED", "message": "This train has already departed for the selected date. Search another date."}}), 409

    passengers = []
    for passenger in payload["passengers"]:
        passengers.append({
            "name": str(passenger["name"]).strip(),
            "age": int(passenger["age"]),
            "gender": passenger["gender"],
            "berth_preference": passenger.get("berth_preference", "No Preference")
        })

    stations = load_json(DATA_DIR / "stations.json", [])
    station_lookup = {station["id"]: station for station in stations}
    now = datetime.now(timezone.utc).isoformat()
    total_fare = int(selected_class["fare"]) * len(passengers)
    fingerprint = sha256(json.dumps({
        "train_id": train["id"],
        "journey_date": payload["journey_date"],
        "selected_class": selected_class["name"],
        "passengers": passengers
    }, sort_keys=True).encode("utf-8")).hexdigest()

    def create_or_reuse(bookings):
        existing = next((item for item in bookings
                         if item["user_id"] == user_id and item.get("request_id") == payload["request_id"]), None)
        if existing:
            if existing.get("request_hash") != fingerprint:
                return "conflict", None
            return "existing", public_booking(existing)

        used = sum(
            len(item["passengers"])
            for item in bookings
            if item["train_id"] == train["id"]
            and item["journey_date"] == payload["journey_date"]
            and item["selected_class"] == selected_class["name"]
            and item["status"] != "cancelled"
        )
        if used + len(passengers) > inventory_count(selected_class.get("availability")):
            return "sold_out", None

        booking = {
            "id": f"BKG-{uuid4().hex[:12].upper()}",
            "reference": f"HT{secrets.token_hex(4).upper()}",
            "request_id": payload["request_id"],
            "request_hash": fingerprint,
            "user_id": user_id,
            "train_id": train["id"],
            "train_number": train["number"],
            "train_name": train["name"],
            "journey_date": payload["journey_date"],
            "origin": station_lookup.get(train["source"]),
            "destination": station_lookup.get(train["destination"]),
            "departure": train["departure"],
            "arrival": train["arrival"],
            "selected_class": selected_class["name"],
            "selected_class_code": selected_class["code"],
            "passengers": passengers,
            "fare": total_fare,
            "status": "pending",
            "created_at": now,
            "updated_at": now,
            "is_simulated": True
        }
        bookings.insert(0, booking)
        return "created", public_booking(booking)

    outcome, booking = update_json(DATA_DIR / "bookings.json", [], create_or_reuse)
    if outcome == "conflict":
        return jsonify({"success": False, "error": {"code": "IDEMPOTENCY_CONFLICT", "message": "This request ID was already used for different booking details."}}), 409
    if outcome == "sold_out":
        return jsonify({"success": False, "error": {"code": "SOLD_OUT", "message": "Not enough seats remain in this class. Search again for current availability."}}), 409
    status = 200 if outcome == "existing" else 201
    return jsonify({"success": True, "data": booking, "message": "Demonstration booking created."}), status

@bookings_bp.get("")
def list_bookings():
    user_id = require_user()
    status = request.args.get("status")
    bookings = load_json(DATA_DIR / "bookings.json", [])
    own = [public_booking(item) for item in bookings if item["user_id"] == user_id]
    if status:
        own = [item for item in own if item["status"] == status]
    return jsonify({"success": True, "data": own})

@bookings_bp.get("/<booking_id>")
def booking_detail(booking_id):
    user_id = require_user()
    bookings = load_json(DATA_DIR / "bookings.json", [])
    booking = next((item for item in bookings if item["id"] == booking_id), None)
    if not booking or (booking["user_id"] != user_id and session.get("role") != "admin"):
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Booking was not found."}}), 404
    return jsonify({"success": True, "data": public_booking(booking)})

@bookings_bp.post("/<booking_id>/cancel")
def cancel_booking(booking_id):
    user_id = require_user()
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        payload = {}
    outcome, booking = update_json(DATA_DIR / "bookings.json", [], lambda bookings: _cancel_booking(
        bookings, booking_id, user_id, payload.get("reason", "Cancelled by user")
    ))
    if outcome == "not_found":
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Booking was not found."}}), 404
    if outcome == "cancelled":
        return jsonify({"success": False, "error": {"code": "ALREADY_CANCELLED", "message": "This booking is already cancelled."}}), 409
    if outcome == "departed":
        return jsonify({"success": False, "error": {"code": "JOURNEY_STARTED", "message": "Past journeys cannot be cancelled."}}), 409
    return jsonify({"success": True, "data": booking, "message": "Demonstration booking cancelled."})

def _cancel_booking(bookings, booking_id, user_id, reason):
    booking = next((item for item in bookings if item["id"] == booking_id), None)
    if not booking or (booking["user_id"] != user_id and session.get("role") != "admin"):
        return "not_found", None
    if booking["status"] == "cancelled":
        return "cancelled", None
    if departure_has_passed(booking["journey_date"], booking["departure"]):
        return "departed", None
    now = datetime.now(timezone.utc).isoformat()
    booking["status"] = "cancelled"
    booking["cancelled_at"] = now
    booking["cancellation_reason"] = str(reason).strip()[:200] or "Cancelled by user"
    booking["updated_at"] = now
    return "success", public_booking(booking)
