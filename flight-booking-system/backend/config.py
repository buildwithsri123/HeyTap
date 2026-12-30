import os
import sys
import zoneinfo
from pathlib import Path
from datetime import timedelta

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT.parent / "frontend"

# Windows has no system IANA directory. Read zone files from the host Python
# installation when its timezone database isn't visible inside the venv.
host_zones = Path(sys.base_prefix) / "Lib/site-packages/tzdata/zoneinfo"
if not zoneinfo.TZPATH and host_zones.is_dir():
    zoneinfo.reset_tzpath([str(host_zones)])


class Config:
    STORAGE_ROOT = ROOT / "storage"
    MAX_CONTENT_LENGTH = 32 * 1024
    SESSION_COOKIE_NAME = "heytap_flights"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("HEYTAP_HTTPS") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)
    SESSION_REFRESH_EACH_REQUEST = False
    ADMIN_TTL = 1800
    HEYTAP_IDENTITY_SECRET = os.getenv("HEYTap_IDENTITY_SECRET", "")
    REQUIRE_SHARED_AUTH = os.getenv("HEYTap_REQUIRE_SHARED_AUTH") == "1"
    # Opt in only from the loopback development launcher.
    LOCAL_SETUP = False
    TRUSTED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
