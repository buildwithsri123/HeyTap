import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "storage" / "data"
SECRET_KEY = os.environ.get("HEYTap_SECRET_KEY", "development-only-change-this-key")
IDENTITY_SECRET = os.environ.get("HEYTap_IDENTITY_SECRET", "")
REQUIRE_SHARED_AUTH = os.environ.get("HEYTap_REQUIRE_SHARED_AUTH") == "1"
JSON_SORT_KEYS = True
