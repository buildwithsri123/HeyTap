import csv
from io import StringIO
from flask import Blueprint, Response, session

from backend.config import DATA_DIR
from backend.storage.json_store import load_json

exports_bp = Blueprint("exports", __name__, url_prefix="/api/exports")

def safe_csv_cell(value):
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value

@exports_bp.get("/train-bookings.csv")
def export_train_bookings():
    user_id = session.get("guest_id")
    bookings = load_json(DATA_DIR / "bookings.json", [])
    own = [item for item in bookings if user_id and item["user_id"] == user_id]
    output = StringIO()
    fieldnames = ["booking_reference","train_number","train_name","journey_date","origin","destination","departure","arrival","selected_class","passenger_count","fare","status","created_at"]
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for booking in own:
        writer.writerow({
            "booking_reference": safe_csv_cell(booking["reference"]),
            "train_number": safe_csv_cell(booking["train_number"]),
            "train_name": safe_csv_cell(booking["train_name"]),
            "journey_date": safe_csv_cell(booking["journey_date"]),
            "origin": safe_csv_cell(booking["origin"]["name"]),
            "destination": safe_csv_cell(booking["destination"]["name"]),
            "departure": safe_csv_cell(booking["departure"]),
            "arrival": safe_csv_cell(booking["arrival"]),
            "selected_class": safe_csv_cell(booking["selected_class"]),
            "passenger_count": len(booking["passengers"]),
            "fare": booking["fare"],
            "status": safe_csv_cell(booking["status"]),
            "created_at": safe_csv_cell(booking["created_at"])
        })
    return Response(output.getvalue(), mimetype="text/csv; charset=utf-8", headers={"Content-Disposition": "attachment; filename=train-bookings.csv"})
