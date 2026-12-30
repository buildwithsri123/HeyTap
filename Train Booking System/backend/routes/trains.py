from flask import Blueprint, jsonify, request
from datetime import date
import re

from backend.config import DATA_DIR
from backend.storage.json_store import load_json
from backend.models.validation import departure_has_passed, validate_search

trains_bp = Blueprint("trains", __name__, url_prefix="/api")

def station_lookup():
    stations = load_json(DATA_DIR / "stations.json", [])
    return {station["id"]: station for station in stations}

def availability_count(value):
    match = re.fullmatch(r"Available\s+(\d+)", str(value), re.IGNORECASE)
    return int(match.group(1)) if match else 0

def duration_minutes(value):
    match = re.fullmatch(r"(\d+)h\s+(\d+)m", str(value))
    if not match:
        return 0
    return int(match.group(1)) * 60 + int(match.group(2))

def booked_count(bookings, train_id, journey_date, class_name):
    return sum(
        len(booking["passengers"])
        for booking in bookings
        if booking["train_id"] == train_id
        and booking["journey_date"] == journey_date
        and booking["selected_class"] == class_name
        and booking["status"] != "cancelled"
    )

@trains_bp.get("/stations")
def stations():
    stations = load_json(DATA_DIR / "stations.json", [])
    return jsonify({"success": True, "data": stations})

@trains_bp.get("/trains/search")
def search_trains():
    payload = request.args.to_dict()
    errors = validate_search(payload)
    if errors:
        return jsonify({"success": False, "error": {"code": "VALIDATION_ERROR", "message": "Check the search details.", "fields": errors}}), 400

    stations = station_lookup()
    origin = str(payload["origin"]).strip().upper()
    destination = str(payload["destination"]).strip().upper()

    def station_match(value):
        for station in stations.values():
            if value in {station["code"].upper(), station["name"].upper(), station["city"].upper()}:
                return station["id"]
        return None

    origin_id = station_match(origin)
    destination_id = station_match(destination)
    if not origin_id:
        return jsonify({"success": False, "error": {"code": "INVALID_STATION", "message": "Origin station was not found.", "fields": {"origin": "Select a valid station."}}}), 400
    if not destination_id:
        return jsonify({"success": False, "error": {"code": "INVALID_STATION", "message": "Destination station was not found.", "fields": {"destination": "Select a valid station."}}}), 400
    if origin_id == destination_id:
        return jsonify({"success": False, "error": {"code": "INVALID_ROUTE", "message": "Origin and destination must be different stations.", "fields": {"destination": "Choose a different destination."}}}), 400

    trains = load_json(DATA_DIR / "trains.json", [])
    bookings = load_json(DATA_DIR / "bookings.json", [])
    requested_class = payload.get("travel_class", "").strip()
    weekday = date.fromisoformat(payload["journey_date"]).strftime("%a")
    results = []
    for train in trains:
        if (train["source"] == origin_id and train["destination"] == destination_id
                and weekday in train["operating_days"]
                and not departure_has_passed(payload["journey_date"], train["departure"])):
            item = dict(train)
            classes = []
            for class_option in train["classes"]:
                if requested_class and class_option["name"] != requested_class:
                    continue
                option = dict(class_option)
                remaining = max(
                    0,
                    availability_count(option.get("availability"))
                    - booked_count(bookings, train["id"], payload["journey_date"], option["name"])
                )
                option["seats_available"] = remaining
                option["availability"] = f"Available {remaining}" if remaining else "Sold out"
                classes.append(option)
            item["classes"] = classes
            if not classes:
                continue
            item["source_station"] = stations[origin_id]
            item["destination_station"] = stations[destination_id]
            item["journey_date"] = payload["journey_date"]
            departure_minutes = int(item["departure"][:2]) * 60 + int(item["departure"][3:])
            item["arrival_day_offset"] = max(
                0,
                (departure_minutes + duration_minutes(item["duration"])) // (24 * 60)
            )
            results.append(item)

    sort_by = payload.get("sort", "departure")
    if sort_by == "fare":
        results.sort(key=lambda train: min(cls["fare"] for cls in train["classes"]))
    elif sort_by == "duration":
        results.sort(key=lambda train: duration_minutes(train["duration"]))
    else:
        results.sort(key=lambda train: train["departure"])

    return jsonify({"success": True, "data": {"journey_date": payload["journey_date"], "trains": results, "count": len(results)}})

@trains_bp.get("/trains/<train_id>")
def train_detail(train_id):
    trains = load_json(DATA_DIR / "trains.json", [])
    train = next((item for item in trains if item["id"] == train_id), None)
    if not train:
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Train was not found."}}), 404
    stations = station_lookup()
    item = dict(train)
    item["source_station"] = stations.get(train["source"])
    item["destination_station"] = stations.get(train["destination"])
    return jsonify({"success": True, "data": item})
