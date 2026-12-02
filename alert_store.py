"""Persistent target-rate alerts evaluated by the scheduler."""
import sqlite3
from datetime import datetime, timezone
from database import DB_PATH, init_db


def init_alerts():
    init_db()
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS rate_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            direction TEXT NOT NULL CHECK(direction IN ('sell','buy')),
            target REAL NOT NULL CHECK(target > 0), amount REAL NOT NULL CHECK(amount > 0),
            enabled INTEGER NOT NULL DEFAULT 1, last_triggered_at TEXT,
            last_bank TEXT, last_rate REAL, created_at TEXT NOT NULL)""")


def list_alerts(enabled_only=False):
    init_alerts()
    where = " WHERE enabled=1" if enabled_only else ""
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute("SELECT * FROM rate_alerts" + where + " ORDER BY id")]


def upsert_default(direction, target, amount):
    init_alerts()
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        row = conn.execute("SELECT id FROM rate_alerts WHERE name='default'").fetchone()
        values = (direction, float(target), float(amount))
        if row:
            conn.execute("UPDATE rate_alerts SET direction=?,target=?,amount=?,enabled=1 WHERE id=?", values + (row[0],))
            return row[0]
        cur = conn.execute("INSERT INTO rate_alerts(name,direction,target,amount,created_at) VALUES('default',?,?,?,?)", values + (datetime.now(timezone.utc).isoformat(),))
        return cur.lastrowid


def disable_default():
    init_alerts()
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.execute("UPDATE rate_alerts SET enabled=0 WHERE name='default'")


def mark_triggered(alert_id, bank, rate):
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.execute("UPDATE rate_alerts SET last_triggered_at=?,last_bank=?,last_rate=? WHERE id=?", (datetime.now(timezone.utc).isoformat(), bank, rate, alert_id))


def evaluate_alerts(rates):
    from alert_workspace import evaluate_target
    triggered = []
    for alert in list_alerts(enabled_only=True):
        result = evaluate_target(rates, alert["direction"] == "sell", alert["amount"], alert["target"])
        if result and result["reached"]:
            mark_triggered(alert["id"], result["bank"], result["current"])
            triggered.append({"alert": alert, "result": result})
    return triggered
