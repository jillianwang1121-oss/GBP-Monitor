import os
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

DATA_DIR = Path(os.getenv("GBP_MONITOR_DATA_DIR", Path(__file__).parent / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "rates.db"
TZ = ZoneInfo("Asia/Shanghai")


def init_db():
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS exchange_rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bank TEXT NOT NULL,
                buy_rate REAL,
                sell_rate REAL,
                cash_buy REAL,
                cash_sell REAL,
                quote_time TEXT,
                collected_at TEXT NOT NULL,
                source TEXT,
                UNIQUE(bank, collected_at)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_bank_time
            ON exchange_rates(bank, collected_at)
        """)


def save_rates(rates):
    init_db()

    saved = 0

    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        for rate in rates:

            if rate.get("状态") != "采集成功":
                continue

            buy = rate.get("现汇买入价")
            sell = rate.get("现汇卖出价")

            if buy is None or sell is None:
                continue

            buy = float(buy)
            sell = float(sell)

            if not 0 < buy <= sell:
                continue

            cursor = conn.execute("""
                INSERT OR IGNORE INTO exchange_rates (
                    bank,
                    buy_rate,
                    sell_rate,
                    cash_buy,
                    cash_sell,
                    quote_time,
                    collected_at,
                    source
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                rate["银行"],
                buy,
                sell,
                rate.get("现钞买入价"),
                rate.get("现钞卖出价"),
                rate.get("报价时间"),
                rate.get("采集时间") or
                datetime.now(TZ).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                rate.get("数据来源")
            ))

            saved += cursor.rowcount

    return saved


def get_history(hours=24):
    init_db()

    start = (
        datetime.now(TZ) - timedelta(hours=hours)
    ).strftime("%Y-%m-%d %H:%M:%S")

    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("""
            SELECT *
            FROM exchange_rates
            WHERE collected_at >= ?
            ORDER BY collected_at ASC
        """, conn, params=(start,))

    if not df.empty:
        df["collected_at"] = pd.to_datetime(
            df["collected_at"]
        )

    return df


def get_record_count():
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM exchange_rates"
        ).fetchone()[0]


if __name__ == "__main__":
    init_db()

    print("数据库创建成功")
    print("数据库位置：", DB_PATH)
    print("历史记录数量：", get_record_count())
