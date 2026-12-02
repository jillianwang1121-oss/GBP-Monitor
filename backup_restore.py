import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from database import DB_PATH, DATA_DIR, init_db


def backup(destination=None):
    init_db()
    target_dir = Path(destination or DATA_DIR / "backups")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / ("rates-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".db")
    with sqlite3.connect(DB_PATH) as source, sqlite3.connect(target) as dest:
        source.backup(dest)
    return target


def restore(source):
    source = Path(source).resolve()
    if not source.is_file() or source.suffix != ".db":
        raise ValueError("恢复文件必须是存在的 .db 文件")
    with sqlite3.connect(source) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("备份数据库完整性检查失败")
    safety = backup()
    with sqlite3.connect(source) as incoming, sqlite3.connect(DB_PATH) as destination:
        incoming.backup(destination)
    return safety


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("backup").add_argument("--destination")
    sub.add_parser("restore").add_argument("source")
    args = parser.parse_args()
    print(backup(args.destination) if args.action == "backup" else restore(args.source))
