import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone
from cloud_storage import read_snapshot
from database import DB_PATH, init_db


def check(require_snapshot=False, max_age_seconds=900):
    init_db()
    with sqlite3.connect(DB_PATH, timeout=5) as conn:
        conn.execute("SELECT 1").fetchone()
    snapshot = read_snapshot()
    if require_snapshot:
        if not snapshot["updated_at"]:
            raise RuntimeError("collector snapshot is missing")
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(snapshot["updated_at"])).total_seconds()
        if age > max_age_seconds:
            raise RuntimeError(f"collector snapshot is stale ({age:.0f}s)")
    return {"database": "ok", "snapshot_available": bool(snapshot["updated_at"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-snapshot", action="store_true")
    parser.add_argument("--max-age-seconds", type=int, default=900)
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.require_snapshot, args.max_age_seconds), ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({"status": "error", "detail": str(exc)}, ensure_ascii=False))
        sys.exit(1)
