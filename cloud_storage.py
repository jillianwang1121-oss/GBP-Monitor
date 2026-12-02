"""Shared on-disk state used by the web and collector containers."""
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(os.getenv("GBP_MONITOR_DATA_DIR", Path(__file__).parent / "data"))
SNAPSHOT_PATH = DATA_DIR / "cache" / "shared_snapshot.json"


def write_snapshot(rates, errors, metadata=None):
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {"rates": rates, "errors": errors,
               "updated_at": datetime.now(timezone.utc).isoformat(),
               "metadata": metadata or {}}
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=SNAPSHOT_PATH.parent, delete=False) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, allow_nan=False)
        temporary = Path(handle.name)
    os.replace(temporary, SNAPSHOT_PATH)
    return payload


def read_snapshot():
    try:
        with SNAPSHOT_PATH.open(encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload.get("rates"), list) or not isinstance(payload.get("errors"), dict):
            raise ValueError("invalid snapshot shape")
        return payload
    except (FileNotFoundError, OSError, ValueError, TypeError, json.JSONDecodeError):
        return {"rates": [], "errors": {}, "updated_at": None, "metadata": {}}
