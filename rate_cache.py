
import json
import os
import tempfile

from pathlib import Path
from threading import RLock
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from data_quality import (
    evaluate_rate,
    parse_quote_time,
    MAX_SPREAD_PERCENT
)


CHINA_TZ = ZoneInfo("Asia/Shanghai")

CACHE_PATH = (
    Path(os.getenv("GBP_MONITOR_DATA_DIR", Path(__file__).parent / "data"))
    / "cache"
    / "latest_rates.json"
)

MAX_CACHE_HOURS = 72

CACHE_LOCK = RLock()


def now_china():

    return datetime.now(CHINA_TZ)


def load_cache(cache_path=CACHE_PATH):

    cache_path = Path(cache_path)

    with CACHE_LOCK:

        if not cache_path.exists():

            return {}

        try:

            with cache_path.open(
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if not isinstance(data, dict):

                return {}

            return {
                bank: rate
                for bank, rate in data.items()
                if isinstance(rate, dict)
            }

        except (
            OSError,
            ValueError,
            TypeError
        ):

            return {}


def write_cache(data, cache_path=CACHE_PATH):

    cache_path = Path(cache_path)

    with CACHE_LOCK:

        cache_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temp_path = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=cache_path.parent,
                delete=False
            ) as file:

                temp_path = Path(file.name)

                json.dump(
                    data,
                    file,
                    ensure_ascii=False,
                    indent=2,
                    allow_nan=False
                )

            os.replace(
                temp_path,
                cache_path
            )

        finally:

            if (
                temp_path is not None
                and temp_path.exists()
            ):

                temp_path.unlink()


def is_cacheable(rate):

    if not rate.get("银行"):

        return False

    if rate.get("是否缓存", False):

        return False

    quality = evaluate_rate(rate)

    if not quality["数值有效"]:

        return False

    if quality["报价时效"] in [
        "过期报价",
        "时间异常"
    ]:

        return False

    spread = quality["价差百分比"]

    if (
        spread is None
        or spread > MAX_SPREAD_PERCENT
    ):

        return False

    status = str(rate.get("状态", ""))

    blocked = [
        "失败",
        "异常",
        "过期",
        "非当日",
        "陈旧",
        "缓存",
        "超过30分钟"
    ]

    if any(
        word in status
        for word in blocked
    ):

        return False

    collected = parse_quote_time(
        rate.get("采集时间")
    )

    if collected is None:

        return False

    age = (
        now_china() - collected
    ).total_seconds()

    if age < -60:

        return False

    if age > MAX_CACHE_HOURS * 3600:

        return False

    return True


def update_cache(
    rates,
    cache_path=CACHE_PATH
):

    with CACHE_LOCK:

        cache = load_cache(cache_path)

        saved = 0

        for rate in rates:

            if not is_cacheable(rate):

                continue

            bank = rate["银行"]

            previous = cache.get(bank, {})

            old_time = parse_quote_time(
                previous.get("采集时间")
            )

            new_time = parse_quote_time(
                rate.get("采集时间")
            )

            if (
                old_time is not None
                and new_time <= old_time
            ):

                continue

            record = dict(rate)

            record["是否缓存"] = False

            record["缓存写入时间"] = (
                now_china().isoformat()
            )

            cache[bank] = record

            saved += 1

        if saved:

            write_cache(
                cache,
                cache_path
            )

        return saved


def get_cached_rate(
    bank,
    error=None,
    cache_path=CACHE_PATH
):

    cache = load_cache(cache_path)

    record = cache.get(bank)

    if not record:

        return None

    collected = parse_quote_time(
        record.get("采集时间")
    )

    if collected is None:

        return None

    age_hours = (
        now_china() - collected
    ).total_seconds() / 3600

    if age_hours < -60 / 3600:

        return None

    if age_hours > MAX_CACHE_HOURS:

        return None

    quality = evaluate_rate(record)

    if not quality["数值有效"]:

        return None

    if quality["报价时效"] in [
        "过期报价",
        "时间异常"
    ]:

        return None

    spread = quality["价差百分比"]

    if (
        spread is None
        or spread > MAX_SPREAD_PERCENT
    ):

        return None

    result = dict(record)

    result["原始状态"] = record.get(
        "状态",
        ""
    )

    result["是否缓存"] = True

    result["缓存时长小时"] = round(
        max(0, age_hours),
        2
    )

    result["状态"] = (
        "缓存报价·本次采集失败"
    )

    result["本次采集异常"] = (
        str(error)
        if error
        else "未获得有效新报价"
    )

    return result


def merge_with_cache(
    rates,
    errors,
    cache_path=CACHE_PATH
):

    # 先保存本次有效报价

    update_cache(
        rates,
        cache_path
    )

    merged = [
        dict(rate)
        for rate in rates
    ]

    existing_banks = {
        rate["银行"]
        for rate in merged
    }

    recovered = []

    # 仅恢复本次采集失败的银行

    for bank, error in errors.items():

        if bank in existing_banks:

            continue

        cached = get_cached_rate(
            bank,
            error,
            cache_path
        )

        if cached is not None:

            merged.append(cached)

            recovered.append(bank)

    return merged, recovered


# 独立测试
# 使用临时目录，不影响真实缓存

if __name__ == "__main__":

    with tempfile.TemporaryDirectory() as folder:

        test_path = (
            Path(folder)
            / "test_rates.json"
        )

        now = now_china()

        time_text = now.strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        sample = {
            "银行": "测试银行A",
            "现汇买入价": 8.68,
            "现汇卖出价": 8.75,
            "现钞买入价": 8.40,
            "现钞卖出价": 8.75,
            "报价时间": time_text,
            "采集时间": time_text,
            "数据来源": "测试数据",
            "状态": "采集成功"
        }

        print(
            "\n========== 缓存系统测试 ==========\n"
        )

        # 测试1：保存有效数据

        saved = update_cache(
            [sample],
            test_path
        )

        assert saved == 1

        print("测试1：有效报价保存 PASS")

        # 测试2：读取缓存

        cached = get_cached_rate(
            "测试银行A",
            "模拟采集超时",
            test_path
        )

        assert cached is not None

        assert cached["是否缓存"] is True

        assert (
            cached["采集时间"]
            == sample["采集时间"]
        )

        print("测试2：读取历史缓存 PASS")

        # 测试3：异常报价不能覆盖缓存

        invalid = dict(sample)

        invalid["现汇买入价"] = 999

        saved = update_cache(
            [invalid],
            test_path
        )

        assert saved == 0

        cached = get_cached_rate(
            "测试银行A",
            cache_path=test_path
        )

        assert (
            cached["现汇买入价"]
            == 8.68
        )

        print("测试3：异常数据拦截 PASS")

        # 测试4：不存在的银行

        missing = get_cached_rate(
            "不存在的银行",
            cache_path=test_path
        )

        assert missing is None

        print("测试4：空缓存处理 PASS")

        # 测试5：采集失败自动恢复

        merged, recovered = merge_with_cache(
            [],
            {
                "测试银行A": "模拟网络超时"
            },
            test_path
        )

        assert len(merged) == 1

        assert recovered == [
            "测试银行A"
        ]

        print("测试5：失败报价恢复 PASS")

        # 测试6：缓存不得参与严格比价

        quality = evaluate_rate(
            merged[0]
        )

        assert (
            quality["允许严格比价"]
            is False
        )

        print("测试6：缓存比价隔离 PASS")

        # 测试7：过期缓存拦截

        old = dict(sample)

        old["采集时间"] = (
            now - timedelta(hours=80)
        ).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        old["报价时间"] = None

        write_cache(
            {"测试银行A": old},
            test_path
        )

        expired = get_cached_rate(
            "测试银行A",
            cache_path=test_path
        )

        assert expired is None

        print("测试7：过期缓存拦截 PASS")

        # 测试8：损坏文件处理

        test_path.write_text(
            "invalid json",
            encoding="utf-8"
        )

        assert load_cache(test_path) == {}

        print("测试8：损坏文件处理 PASS")

        print("\n测试通过：8/8")
