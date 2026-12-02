
import json
import math
import os
import tempfile

from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from threading import RLock

from data_quality import parse_quote_time


CHINA_TZ = ZoneInfo("Asia/Shanghai")

CACHE_PATH = (
    Path(os.getenv("GBP_MONITOR_DATA_DIR", Path(__file__).parent / "data"))
    / "cache"
    / "digital_rates.json"
)

MAX_CACHE_HOURS = 24

CACHE_LOCK = RLock()


# ============================
# 时间工具
# ============================

def now_china():

    return datetime.now(CHINA_TZ)


def get_age_hours(rate, now=None):

    if now is None:
        now = now_china()

    collected = parse_quote_time(
        rate.get("采集时间")
    )

    if collected is None:
        return None

    return (
        now - collected
    ).total_seconds() / 3600


# ============================
# 数据有效性检查
# ============================

def is_valid_rate(rate):

    if not isinstance(rate, dict):
        return False

    if rate.get("平台") != "Revolut":
        return False

    if not str(
        rate.get("报价类型") or ""
    ).strip():
        return False

    direction = str(
        rate.get("兑换方向") or ""
    ).replace(" ", "").replace("->", "→")

    if direction != "GBP→CNY":
        return False

    try:

        fx = float(
            rate.get("参考汇率")
        )

        if not math.isfinite(fx):
            return False

        if not 3 <= fx <= 20:
            return False

        fee = rate.get(
            "页面示例费用GBP"
        )

        if fee is not None:

            fee = float(fee)

            if not math.isfinite(fee):
                return False

            if fee < 0:
                return False

    except (
        TypeError,
        ValueError,
        OverflowError
    ):

        return False

    age = get_age_hours(rate)

    if age is None:
        return False

    if age < -60 / 3600:
        return False

    if age >= MAX_CACHE_HOURS:
        return False

    return True


def make_cache_key(rate):

    return (
        str(rate["平台"])
        + "|"
        + str(rate["报价类型"])
    )


# ============================
# 读取缓存
# ============================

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
                key: value
                for key, value in data.items()
                if isinstance(value, dict)
            }

        except (
            OSError,
            ValueError,
            TypeError
        ):

            return {}


# ============================
# 安全写入缓存
# ============================

def write_cache(
    data,
    cache_path=CACHE_PATH
):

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


# ============================
# 保存成功采集的报价
# ============================

def update_cache(
    rates,
    cache_path=CACHE_PATH
):

    with CACHE_LOCK:

        cache = load_cache(
            cache_path
        )

        saved = 0

        for rate in rates:

            if rate.get(
                "是否缓存",
                False
            ):
                continue

            if not is_valid_rate(rate):
                continue

            key = make_cache_key(rate)

            previous = cache.get(key)

            if previous:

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

            record["参考汇率"] = float(
                record["参考汇率"]
            )

            fee = record.get(
                "页面示例费用GBP"
            )

            record["页面示例费用GBP"] = (
                float(fee)
                if fee is not None
                else None
            )

            record["是否缓存"] = False

            record["缓存写入时间"] = (
                now_china().isoformat()
            )

            cache[key] = record

            saved += 1

        if saved:

            write_cache(
                cache,
                cache_path
            )

        return saved


# ============================
# 获取仍然有效的缓存
# ============================

def get_cached_rates(
    cache_path=CACHE_PATH
):

    cache = load_cache(
        cache_path
    )

    results = []

    for rate in cache.values():

        if not is_valid_rate(rate):
            continue

        record = dict(rate)

        record["原始状态"] = rate.get(
            "状态"
        )

        record["是否缓存"] = True

        record["缓存时长小时"] = round(
            max(0, get_age_hours(rate)),
            2
        )

        record["状态"] = (
            "历史缓存参考报价"
        )

        results.append(record)

    return results


# ============================
# 合并本次报价与历史缓存
# ============================

def merge_digital_rates(
    rates,
    errors,
    cache_path=CACHE_PATH
):

    valid_rates = []

    all_errors = list(errors or [])

    for rate in rates or []:

        if not is_valid_rate(rate):

            all_errors.append({
                "平台": "Revolut",
                "错误": (
                    "采集结果未通过基础有效性检查"
                )
            })

            continue

        if rate.get("是否缓存", False):
            continue

        record = dict(rate)

        record["参考汇率"] = float(
            record["参考汇率"]
        )

        record["是否缓存"] = False

        record["缓存时长小时"] = None

        valid_rates.append(record)

    try:

        update_cache(
            valid_rates,
            cache_path
        )

    except Exception as error:

        all_errors.append({
            "平台": "Revolut缓存",
            "错误": str(error)
        })

    merged = {
        make_cache_key(rate): rate
        for rate in valid_rates
    }

    recovered = []

    for rate in get_cached_rates(
        cache_path
    ):

        key = make_cache_key(rate)

        if key in merged:
            continue

        rate["状态"] = (
            "缓存恢复·本次未获得新报价"
        )

        merged[key] = rate

        recovered.append(
            rate["报价类型"]
        )

    return (
        list(merged.values()),
        all_errors,
        recovered
    )


# ============================
# 重新检查展示数据的有效期
# ============================

def prepare_display_rates(rates):

    results = []

    for rate in rates:

        if not is_valid_rate(rate):
            continue

        record = dict(rate)

        age = max(
            0,
            get_age_hours(record)
        )

        record["采集距今分钟"] = round(
            age * 60,
            2
        )

        if record.get("是否缓存"):

            record["缓存时长小时"] = round(
                age,
                2
            )

        results.append(record)

    return results


# ============================
# 独立功能测试
# ============================

if __name__ == "__main__":

    from tempfile import TemporaryDirectory

    print(
        "\n========== Revolut缓存引擎测试 ==========\n"
    )

    def sample_rate(
        quote_type,
        fx=8.6432,
        hours_ago=0,
        fee=None
    ):

        return {
            "平台": "Revolut",
            "报价类型": quote_type,
            "兑换方向": "GBP → CNY",
            "参考汇率": fx,
            "页面示例费用GBP": fee,
            "报价时间": None,
            "采集时间": (
                now_china()
                - timedelta(hours=hours_ago)
            ).strftime("%Y-%m-%d %H:%M:%S"),
            "状态": "参考报价"
        }

    with TemporaryDirectory() as directory:

        path = (
            Path(directory)
            / "test_cache.json"
        )

        fx = sample_rate(
            "货币兑换",
            fee=10
        )

        transfer = sample_rate(
            "跨境汇款",
            fx=8.64322
        )

        # 测试1：正常保存

        assert update_cache(
            [fx, transfer],
            path
        ) == 2

        print("测试1：正常保存 PASS")

        # 测试2：独立保存两种报价

        assert len(
            load_cache(path)
        ) == 2

        print("测试2：报价类型隔离 PASS")

        # 测试3：重启后读取缓存

        cached = get_cached_rates(path)

        assert len(cached) == 2

        assert all(
            rate["是否缓存"]
            for rate in cached
        )

        print("测试3：持久化缓存读取 PASS")

        # 测试4：部分采集失败

        merged, errors, recovered = (
            merge_digital_rates(
                [fx],
                [{
                    "平台": "Revolut",
                    "错误": "模拟汇款报价失败"
                }],
                path
            )
        )

        assert len(merged) == 2

        assert recovered == [
            "跨境汇款"
        ]

        print("测试4：部分失败恢复 PASS")

        # 测试5：全部采集失败

        merged, errors, recovered = (
            merge_digital_rates(
                [],
                [{
                    "平台": "Revolut",
                    "错误": "模拟网络故障"
                }],
                path
            )
        )

        assert len(merged) == 2

        assert len(recovered) == 2

        print("测试5：全部失败恢复 PASS")

        # 测试6：异常汇率拦截

        invalid = sample_rate(
            "货币兑换",
            fx=999
        )

        assert update_cache(
            [invalid],
            path
        ) == 0

        print("测试6：异常汇率拦截 PASS")

        # 测试7：保留原始采集时间

        cached = get_cached_rates(path)

        fx_cached = next(
            rate for rate in cached
            if rate["报价类型"] == "货币兑换"
        )

        assert (
            fx_cached["采集时间"]
            == fx["采集时间"]
        )

        print("测试7：原始时间保留 PASS")

        # 测试8：未知费用不变成0

        transfer_cached = next(
            rate for rate in cached
            if rate["报价类型"] == "跨境汇款"
        )

        assert (
            transfer_cached["页面示例费用GBP"]
            is None
        )

        print("测试8：未知费用保留 PASS")

        # 测试9：过期缓存拦截

        expired = sample_rate(
            "货币兑换",
            hours_ago=25
        )

        write_cache(
            {
                make_cache_key(expired):
                    expired
            },
            path
        )

        assert get_cached_rates(path) == []

        print("测试9：过期缓存拦截 PASS")

        # 测试10：未来时间拦截

        future = sample_rate(
            "货币兑换",
            hours_ago=-2
        )

        assert not is_valid_rate(future)

        print("测试10：未来时间拦截 PASS")

        # 测试11：缓存损坏容错

        path.write_text(
            "invalid json",
            encoding="utf-8"
        )

        assert load_cache(path) == {}

        print("测试11：损坏缓存容错 PASS")

        # 测试12：展示时重新检查时效

        assert prepare_display_rates(
            [expired]
        ) == []

        print("测试12：展示时效复核 PASS")

    print("\n测试通过：12/12")
