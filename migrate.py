"""Idempotent schema migration entry point."""
from alert_store import init_alerts
from database import init_db


def migrate():
    init_db()
    init_alerts()


if __name__ == "__main__":
    migrate()
    print("V3.0 数据库迁移完成")
