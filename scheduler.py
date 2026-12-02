"""Independent collector. It never enables a source absent from the explicit allow-list."""
import argparse
import logging
import os
import time
from comparison_service import select_history_rates
from database import save_rates
from rates_service import BANK_COLLECTORS, get_live_rates
from cloud_storage import write_snapshot
from alert_store import evaluate_alerts
from source_policy import approved_names

LOG = logging.getLogger("gbp-monitor.scheduler")


def allowed_collectors():
    names = approved_names(BANK_COLLECTORS)
    return {name: BANK_COLLECTORS[name] for name in names}


def collect_once():
    collectors = allowed_collectors()
    started = time.perf_counter()
    rates, errors = get_live_rates(collectors=collectors)
    saved = save_rates(select_history_rates(rates))
    triggered = evaluate_alerts(rates)
    write_snapshot(rates, errors, {"duration_seconds": round(time.perf_counter()-started, 2),
                                   "saved_rows": saved, "allowed_sources": list(collectors),
                                   "triggered_alerts": len(triggered)})
    LOG.info("collection complete rates=%s errors=%s saved=%s alerts=%s", len(rates), len(errors), saved, len(triggered))
    return not errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s %(message)s")
    interval = max(60, int(os.getenv("GBP_MONITOR_INTERVAL_SECONDS", "300")))
    while True:
        try:
            collect_once()
        except Exception:
            LOG.exception("collection failed")
            if args.once:
                raise
        if args.once:
            return
        time.sleep(interval)


if __name__ == "__main__":
    main()
