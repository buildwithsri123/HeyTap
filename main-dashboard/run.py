import os
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from backend.storage.json_store import DATA_DIR, load_or_create_secret

IDENTITY_SECRET = load_or_create_secret(DATA_DIR / "identity.key")
os.environ["HEYTap_IDENTITY_SECRET"] = IDENTITY_SECRET
os.environ["HEYTap_REQUIRE_SHARED_AUTH"] = "1"

from backend.app import app, make_identity_headers

ROOT_DIR = Path(__file__).resolve().parent.parent
FLIGHT_DIR = ROOT_DIR / "flight-booking-system"
TRAIN_DIR = ROOT_DIR / "Train Booking System"
SERVICES = (
    ("Flight", 5000, FLIGHT_DIR, [sys.executable, "-m", "backend.app"], b"Book flights"),
    (
        "Train",
        5001,
        TRAIN_DIR,
        [
            sys.executable,
            "-c",
            "from backend.app import app; app.run(host='127.0.0.1', port=5001, debug=False)",
        ],
        b"Train Booking",
    ),
)


def service_status(port, marker):
    try:
        identity = make_identity_headers("0" * 32, IDENTITY_SECRET)
        with urlopen(Request(
            f"http://127.0.0.1:{port}/",
            headers=identity,
        ), timeout=1) as response:
            body = response.read(20000)
        with urlopen(f"http://127.0.0.1:{port}/api/internal/shared-auth", timeout=1) as response:
            auth_status = json.load(response)
        if not isinstance(auth_status, dict):
            return False
        status_data = auth_status.get("data", auth_status)
        enabled = isinstance(status_data, dict) and status_data.get("shared_auth") is True
        return marker in body and enabled
    except (URLError, ValueError):
        return False


def port_is_listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.25):
            return True
    except OSError:
        return False


def wait_for_service(process, port, marker, name):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{name} exited before becoming ready.")
        if service_status(port, marker):
            return
        time.sleep(0.25)
    raise RuntimeError(f"{name} did not become ready on 127.0.0.1:{port}.")


def start_modules():
    owned_processes = []
    child_env = os.environ.copy()
    try:
        for name, port, working_dir, command, marker in SERVICES:
            if service_status(port, marker):
                continue
            if port_is_listening(port):
                raise RuntimeError(
                    f"{name} is already running without shared-account authentication. "
                    f"Stop the standalone {name} server on port {port}, then run the dashboard again."
                )
            process = subprocess.Popen(command, cwd=working_dir, env=child_env)
            owned_processes.append(process)
            wait_for_service(process, port, marker, name)
        return owned_processes
    except Exception:
        stop_modules(owned_processes)
        raise


def stop_modules(processes):
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    processes = start_modules()
    try:
        app.run(host="127.0.0.1", port=5002, debug=False, use_reloader=False)
    finally:
        stop_modules(processes)


if __name__ == "__main__":
    main()
