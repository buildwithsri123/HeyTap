import json
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path

_LOCKS = {}
_LOCKS_GUARD = threading.Lock()

def _lock_for(path):
    with _LOCKS_GUARD:
        return _LOCKS.setdefault(str(path), threading.RLock())

def load_json(path, default):
    path = Path(path)
    lock = _lock_for(path)
    with lock:
        if not path.exists():
            save_json(path, default)
            return default
        try:
            with path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
        except (json.JSONDecodeError, OSError):
            backup_path = path.with_suffix(path.suffix + ".corrupt")
            if path.exists():
                shutil.copy2(path, backup_path)
            save_json(path, default)
            return default

def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = _lock_for(path)
    with lock:
        backup_dir = path.parent.parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        if path.exists():
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup_path = backup_dir / f"{path.stem}-{timestamp}.json"
            shutil.copy2(path, backup_path)
        temp_path = path.with_name(path.name + ".tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.flush()
        temp_path.replace(path)

def update_json(path, default, update):
    path = Path(path)
    lock = _lock_for(path)
    with lock:
        data = load_json(path, default)
        result = update(data)
        save_json(path, data)
        return result
