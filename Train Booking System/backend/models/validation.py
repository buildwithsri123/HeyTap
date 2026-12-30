from datetime import date, datetime, time

GENDERS = {"Male", "Female", "Other"}
BERTH_PREFERENCES = {"No Preference", "Lower", "Middle", "Upper", "Side Lower", "Side Upper"}

def parse_iso_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None

def departure_has_passed(journey_date, departure, current=None):
    day = parse_iso_date(journey_date)
    try:
        departure_time = time.fromisoformat(departure)
    except (TypeError, ValueError):
        return False
    if not day:
        return False
    current = current or datetime.now()
    return datetime.combine(day, departure_time) <= current

def validate_search(payload):
    errors = {}
    origin = str(payload.get("origin", "")).strip()
    destination = str(payload.get("destination", "")).strip()
    journey_date = str(payload.get("journey_date", "")).strip()
    if not origin:
        errors["origin"] = "Origin is required."
    if not destination:
        errors["destination"] = "Destination is required."
    if origin and destination and origin.upper() == destination.upper():
        errors["destination"] = "Destination must be different from origin."
    parsed = parse_iso_date(journey_date)
    if not parsed:
        errors["journey_date"] = "Enter a valid journey date."
    elif parsed < date.today():
        errors["journey_date"] = "Journey date cannot be in the past."
    return errors

def validate_booking(payload):
    errors = {}
    if not isinstance(payload, dict):
        return {"booking": "Booking details must be an object."}
    if not payload.get("train_id"):
        errors["train_id"] = "Select a train."
    if not payload.get("journey_date"):
        errors["journey_date"] = "Journey date is required."
    else:
        parsed_date = parse_iso_date(str(payload["journey_date"]))
        if not parsed_date:
            errors["journey_date"] = "Enter a valid journey date."
        elif parsed_date < date.today():
            errors["journey_date"] = "Journey date cannot be in the past."
    if not payload.get("selected_class"):
        errors["selected_class"] = "Select a travel class."
    request_id = payload.get("request_id")
    if not isinstance(request_id, str) or not 12 <= len(request_id) <= 64:
        errors["request_id"] = "A valid booking request ID is required."
    passengers = payload.get("passengers")
    if not isinstance(passengers, list) or not passengers:
        errors["passengers"] = "Add at least one passenger."
    elif len(passengers) > 6:
        errors["passengers"] = "A maximum of six passengers is allowed."
    else:
        passenger_errors = []
        for index, passenger in enumerate(passengers):
            if not isinstance(passenger, dict):
                passenger_errors.append({"index": index, "fields": {"passenger": "Enter valid passenger details."}})
                continue
            item = {}
            name = str(passenger.get("name", "")).strip()
            gender = passenger.get("gender")
            berth = passenger.get("berth_preference", "No Preference")
            try:
                age_value = passenger.get("age")
                age = int(age_value)
                if isinstance(age_value, bool) or str(age_value).strip() != str(age):
                    raise ValueError
            except (TypeError, ValueError):
                age = 0
            if not 2 <= len(name) <= 80:
                item["name"] = "Name must be between 2 and 80 characters."
            if age < 1 or age > 120:
                item["age"] = "Age must be between 1 and 120."
            if gender not in GENDERS:
                item["gender"] = "Select a valid gender."
            if berth not in BERTH_PREFERENCES:
                item["berth_preference"] = "Select a valid berth preference."
            if item:
                passenger_errors.append({"index": index, "fields": item})
        if passenger_errors:
            errors["passenger_details"] = passenger_errors
    return errors
