"""Fail-closed parsing for the approved collector allow-list."""
import os


def approved_names(available, raw=None):
    raw = os.getenv("GBP_MONITOR_ALLOWED_SOURCES", "") if raw is None else raw
    names = [name.strip() for name in raw.split(",") if name.strip()]
    unknown = sorted(set(names) - set(available))
    if unknown:
        raise ValueError("未识别的数据源: " + ", ".join(unknown))
    if not names:
        raise ValueError("GBP_MONITOR_ALLOWED_SOURCES 为空；为防止未获准采集，任务已停止")
    return names
