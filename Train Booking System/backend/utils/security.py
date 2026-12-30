import hashlib
import hmac
import re
import secrets
import time

def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return f"pbkdf2_sha256${salt}${digest.hex()}"

def verify_password(password, encoded):
    try:
        algorithm, salt, digest = encoded.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000).hex()
        return hmac.compare_digest(candidate, digest)
    except (AttributeError, ValueError):
        return False

def verify_shared_identity(headers, secret):
    user_id = headers.get("X-HeyTap-User", "")
    timestamp = headers.get("X-HeyTap-Timestamp", "")
    supplied = headers.get("X-HeyTap-Signature", "")
    if not secret or not re.fullmatch(r"[a-f0-9]{32}", user_id):
        return None
    try:
        issued = int(timestamp)
    except (TypeError, ValueError):
        return None
    if abs(int(time.time()) - issued) > 60:
        return None
    expected = hmac.new(
        secret.encode("ascii"),
        f"{user_id}.{timestamp}".encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return user_id if supplied.isascii() and hmac.compare_digest(supplied, expected) else None
