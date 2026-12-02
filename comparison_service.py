
from data_quality import (
    evaluate_rate,
    REFERENCE_BANKS,
    MAX_SPREAD_PERCENT
)


STRICT_MODE = "严格比价模式"

REFERENCE_MODE = "参考比价模式"


def can_compare(
    rate,
    mode=REFERENCE_MODE
):

    if mode not in [
        STRICT_MODE,
        REFERENCE_MODE
    ]:

        raise ValueError("未知比价模式")

    quality = evaluate_rate(rate)

    # 缓存报价禁止参与比价

    if rate.get("是否缓存", False):

        return False

    # 数值无效

    if not quality["数值有效"]:

        return False

    # 未核实交易口径的银行

    if rate.get("银行") in REFERENCE_BANKS:

        return False

    # 拦截异常状态

    status = str(
        rate.get("状态", "")
    )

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
        word in status
        for word in blocked_words
    ):

        return False

    if status != "采集成功":

        return False

    # 异常价差

    spread = quality["价差百分比"]

    if (
        spread is None
        or spread > MAX_SPREAD_PERCENT
    ):

        return False

    # 报价过期或时间异常

    if quality["报价时效"] in [
        "过期报价",
        "时间异常"
    ]:

        return False

    # 严格比价

    if mode == STRICT_MODE:

        return quality["允许严格比价"]

    # 参考比价

    return quality["报价时效"] in [
        "近期报价",
        "延迟报价",
        "未知"
    ]


def select_comparable_rates(
    rates,
    mode=REFERENCE_MODE
):

    return [
        rate
        for rate in rates
        if can_compare(rate, mode)
    ]


def select_history_rates(rates):

    return select_comparable_rates(
        rates,
        STRICT_MODE
    )


def select_alert_rates(rates):

    return select_comparable_rates(
        rates,
        STRICT_MODE
    )


def build_ranking(
    rates,
    is_sell=True,
    mode=REFERENCE_MODE
):

    rate_col = (
        "现汇买入价"
        if is_sell
        else "现汇卖出价"
    )

    comparable = select_comparable_rates(
        rates,
        mode
    )

    return sorted(
        comparable,
        key=lambda rate: float(
            rate[rate_col]
        ),
        reverse=is_sell
    )


# 独立测试

if __name__ == "__main__":

    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    now = datetime.now(
        ZoneInfo("Asia/Shanghai")
    )

    fresh = now.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    delayed = (
        now - timedelta(hours=2)
    ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    expired = (
        now - timedelta(days=2)
    ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    base = {
        "银行": "测试银行",
        "现汇买入价": 8.68,
        "现汇卖出价": 8.75,
        "报价时间": fresh,
        "采集时间": fresh,
        "状态": "采集成功",
        "是否缓存": False
    }

    tests = [
        (
            "近期报价",
            dict(base),
            True,
            True
        ),
        (
            "延迟报价",
            {
                **base,
                "报价时间": delayed
            },
            True,
            False
        ),
        (
            "时效未知",
            {
                **base,
                "报价时间": None
            },
            True,
            False
        ),
        (
            "过期报价",
            {
                **base,
                "报价时间": expired
            },
            False,
            False
        ),
        (
            "缓存报价",
            {
                **base,
                "是否缓存": True
            },
            False,
            False
        ),
        (
            "待核实银行",
            {
                **base,
                "银行": "浦发银行"
            },
            False,
            False
        ),
        (
            "异常价差",
            {
                **base,
                "现汇卖出价": 9.50
            },
            False,
            False
        ),
        (
            "无效数据",
            {
                **base,
                "现汇买入价": 900
            },
            False,
            False
        )
    ]

    print("\n========== 双模式比价测试 ==========\n")

    passed = 0

    for name, rate, ref_expected, strict_expected in tests:

        reference = can_compare(
            rate,
            REFERENCE_MODE
        )

        strict = can_compare(
            rate,
            STRICT_MODE
        )

        success = (
            reference == ref_expected
            and strict == strict_expected
        )

        if success:

            passed += 1

        print(
            f"{name} | "
            f"参考模式: {reference} | "
            f"严格模式: {strict} | "
            f"{'PASS' if success else 'FAIL'}"
        )

    print(
        f"\n测试通过：{passed}/{len(tests)}"
    )

    assert passed == len(tests)

    # 验证两个换汇方向的排序

    bank_a = {
        **base,
        "银行": "测试银行A",
        "现汇买入价": 8.68,
        "现汇卖出价": 8.74
    }

    bank_b = {
        **base,
        "银行": "测试银行B",
        "现汇买入价": 8.69,
        "现汇卖出价": 8.76
    }

    sell_ranking = build_ranking(
        [bank_a, bank_b],
        is_sell=True
    )

    buy_ranking = build_ranking(
        [bank_a, bank_b],
        is_sell=False
    )

    assert sell_ranking[0]["银行"] == "测试银行B"

    assert buy_ranking[0]["银行"] == "测试银行A"

    print("英镑结汇排序：PASS")

    print("人民币购汇排序：PASS")
