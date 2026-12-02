
import math

from datetime import datetime
from zoneinfo import ZoneInfo


CHINA_TZ = ZoneInfo("Asia/Shanghai")

# 数据质量检测参数

MIN_RATE = 3.0
MAX_RATE = 20.0

MAX_SPREAD_PERCENT = 5.0

FRESH_MINUTES = 30
STALE_MINUTES = 1440
FUTURE_TOLERANCE_SECONDS = 60


# 暂不参与正式比价的银行

REFERENCE_BANKS = {
    "工商银行",
    "平安银行",
    "汇丰银行",
    "中信银行",
    "兴业银行",
    "浦发银行"
}


def parse_number(value):

    try:

        number = float(value)

        if not math.isfinite(number):
            return None

        return number

    except (TypeError, ValueError, OverflowError):

        return None


def parse_quote_time(value):

    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y.%m.%d %H:%M:%S",
        "%Y年%m月%d日 %H:%M:%S"
    ]

    for fmt in formats:

        try:

            result = datetime.strptime(value, fmt)

            return result.replace(
                tzinfo=CHINA_TZ
            )

        except ValueError:

            continue

    try:

        result = datetime.fromisoformat(value)

        if result.tzinfo is None:

            # 暂按北京时间解释无时区时间
            result = result.replace(
                tzinfo=CHINA_TZ
            )

        return result.astimezone(CHINA_TZ)

    except ValueError:

        return None



def check_freshness(value, now=None):

    if now is None:

        now = datetime.now(CHINA_TZ)

    unknown = {
        "报价时效": "未知",
        "报价延迟分钟": None
    }

    if value is None:

        return unknown

    text = str(value).strip()

    if not text:

        return unknown

    # 仅有日期的报价
    # 不虚构具体报价时刻

    date_formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%Y年%m月%d日"
    ]

    for fmt in date_formats:

        try:

            quote_date = datetime.strptime(
                text, fmt
            ).date()

        except ValueError:

            continue

        if quote_date > now.date():

            return {
                "报价时效": "时间异常",
                "报价延迟分钟": None
            }

        from datetime import timedelta

        latest_possible = datetime.combine(
            quote_date + timedelta(days=1),
            datetime.min.time(),
            tzinfo=CHINA_TZ
        )

        minimum_age = (
            now - latest_possible
        ).total_seconds() / 60

        if minimum_age >= STALE_MINUTES:

            return {
                "报价时效": "过期报价",
                "报价延迟分钟": None
            }

        return unknown

    # 完整日期及时间

    quote_time = parse_quote_time(value)

    if quote_time is None:

        return unknown

    age_seconds = (
        now - quote_time
    ).total_seconds()

    age_minutes = age_seconds / 60

    if age_seconds < -FUTURE_TOLERANCE_SECONDS:

        freshness = "时间异常"

    elif age_minutes <= FRESH_MINUTES:

        freshness = "近期报价"

    elif age_minutes <= STALE_MINUTES:

        freshness = "延迟报价"

    else:

        freshness = "过期报价"

    return {
        "报价时效": freshness,
        "报价延迟分钟": round(
            max(0, age_minutes), 2
        )
    }



def evaluate_rate(rate, now=None):

    bank = rate.get("银行", "未知银行")

    original_status = str(
        rate.get("状态", "")
    )

    buy = parse_number(
        rate.get("现汇买入价")
    )

    sell = parse_number(
        rate.get("现汇卖出价")
    )

    issues = []

    valid = True

    spread = None
    spread_percent = None

    # 1. 检查必要字段

    if buy is None or sell is None:

        issues.append(
            "买入价或卖出价缺失或无效"
        )

        valid = False

    else:

        # 2. 检查数值范围

        if not (
            MIN_RATE <= buy <= MAX_RATE
            and MIN_RATE <= sell <= MAX_RATE
        ):

            issues.append(
                "汇率超出预设合理范围"
            )

            valid = False

        # 3. 检查买卖价逻辑

        if buy > sell:

            issues.append(
                "买入价高于卖出价"
            )

            valid = False

        # 4. 检查买卖价差

        if valid:

            spread = round(
                sell - buy, 5
            )

            midpoint = (
                buy + sell
            ) / 2

            spread_percent = round(
                (sell - buy) / midpoint * 100,
                4
            )

            if spread_percent > MAX_SPREAD_PERCENT:

                issues.append(
                    "买卖价差超过预设阈值"
                )

    # 5. 检查报价时效

    freshness = check_freshness(
        rate.get("报价时间"),
        now
    )

    freshness_status = freshness["报价时效"]

    if freshness_status == "未知":

        issues.append("报价时间未知")

    elif freshness_status == "延迟报价":

        issues.append("报价存在延迟")

    elif freshness_status == "过期报价":

        issues.append("报价已超过24小时")

    elif freshness_status == "时间异常":

        issues.append("报价时间异常")

    # 6. 检查原有交易分类

    reference_only = bank in REFERENCE_BANKS

    blocked_words = [
        "待核实",
        "非当日",
        "过期",
        "陈旧",
        "异常",
        "失败",
        "缓存"
    ]

    if any(
        word in original_status
        for word in blocked_words
    ):

        reference_only = True

    if reference_only:

        issues.append(
            "交易口径或原始状态待核实"
        )

    # 7. 检查是否来自历史缓存

    is_cached = bool(
        rate.get("是否缓存", False)
    )

    if is_cached:

        issues.append(
            "当前展示上次成功报价"
        )

    # 8. 综合质量分类

    if not valid:

        quality = "无效数据"

    elif freshness_status == "时间异常":

        quality = "时间异常"

    elif is_cached:

        quality = "缓存报价"

    elif freshness_status == "过期报价":

        quality = "过期报价"

    elif (
        spread_percent is not None
        and spread_percent > MAX_SPREAD_PERCENT
    ):

        quality = "异常价差"

    elif reference_only:

        quality = "待核实参考报价"

    elif freshness_status == "未知":

        quality = "时效未知"

    elif freshness_status == "延迟报价":

        quality = "延迟报价"

    else:

        quality = "基础检查通过"

    # 9. 严格比较规则

    can_rank = (
        valid
        and not reference_only
        and not is_cached
        and freshness_status == "近期报价"
        and spread_percent is not None
        and spread_percent <= MAX_SPREAD_PERCENT
    )

    return {
        "银行": bank,
        "数据质量": quality,
        "数值有效": valid,
        "报价时效": freshness_status,
        "报价延迟分钟": freshness[
            "报价延迟分钟"
        ],
        "买卖价差": spread,
        "价差百分比": spread_percent,
        "是否缓存": is_cached,
        "允许严格比价": can_rank,
        "问题说明": (
            "；".join(issues)
            if issues
            else "未发现基础异常"
        )
    }


def evaluate_all_rates(rates):

    now = datetime.now(CHINA_TZ)

    return [
        evaluate_rate(rate, now)
        for rate in rates
    ]


# 独立测试

if __name__ == "__main__":

    from datetime import timedelta

    now = datetime.now(CHINA_TZ)

    fresh_time = now.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    old_time = (
        now - timedelta(days=3)
    ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    test_rates = [
        {
            "银行": "测试银行A",
            "现汇买入价": 8.6875,
            "现汇卖出价": 8.7572,
            "报价时间": fresh_time,
            "状态": "采集成功"
        },
        {
            "银行": "测试银行B",
            "现汇买入价": 8.90,
            "现汇卖出价": 8.70,
            "报价时间": fresh_time,
            "状态": "采集成功"
        },
        {
            "银行": "测试银行C",
            "现汇买入价": 867.75,
            "现汇卖出价": 875.72,
            "报价时间": fresh_time,
            "状态": "采集成功"
        },
        {
            "银行": "兴业银行",
            "现汇买入价": 8.6875,
            "现汇卖出价": 8.7572,
            "报价时间": None,
            "状态": "参考报价·报价时效待核实"
        },
        {
            "银行": "汇丰银行",
            "现汇买入价": 8.5564,
            "现汇卖出价": 8.9107,
            "报价时间": old_time,
            "状态": "非当日报价"
        },
        {
            "银行": "测试银行D",
            "现汇买入价": 8.60,
            "现汇卖出价": 8.70,
            "报价时间": fresh_time,
            "状态": "缓存报价",
            "是否缓存": True
        },
        {
            "银行": "测试银行E",
            "现汇买入价": 8.60,
            "现汇卖出价": 9.30,
            "报价时间": fresh_time,
            "状态": "采集成功"
        },
        {
            "银行": "测试银行F",
            "现汇买入价": 8.60,
            "现汇卖出价": 8.70,
            "报价时间": None,
            "状态": "采集成功"
        }
    ]

    expected = [
        "基础检查通过",
        "无效数据",
        "无效数据",
        "待核实参考报价",
        "过期报价",
        "缓存报价",
        "异常价差",
        "时效未知"
    ]

    results = evaluate_all_rates(
        test_rates
    )

    passed = 0

    print("\n========== 数据质量测试 ==========\n")

    for result, target in zip(
        results, expected
    ):

        success = (
            result["数据质量"] == target
        )

        if success:
            passed += 1

        print(
            result["银行"],
            "：",
            result["数据质量"]
        )

        print(
            "问题说明：",
            result["问题说明"]
        )

        print(
            "允许严格比价：",
            result["允许严格比价"]
        )

        print(
            "测试结果：",
            "PASS" if success else "FAIL"
        )

        print("-" * 45)

    print(
        f"\n测试通过：{passed}/{len(expected)}"
    )

    assert passed == len(expected), "存在未通过的测试"
