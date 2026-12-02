
from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_HALF_UP
)


# ============================
# 金额及汇率精度配置
# ============================

MONEY_PRECISION = Decimal("0.01")

RATE_PRECISION = Decimal("0.00001")

PERCENT_PRECISION = Decimal("0.0001")


# ============================
# 基础数值处理
# ============================

def to_decimal(value, field_name):

    if value is None:

        raise ValueError(
            f"{field_name}尚未填写"
        )

    try:

        number = Decimal(str(value))

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ):

        raise ValueError(
            f"{field_name}必须为有效数字"
        )

    if not number.is_finite():

        raise ValueError(
            f"{field_name}必须为有限数字"
        )

    return number


def round_money(value):

    return value.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP
    )


def round_rate(value):

    return value.quantize(
        RATE_PRECISION,
        rounding=ROUND_HALF_UP
    )


def round_percent(value):

    return value.quantize(
        PERCENT_PRECISION,
        rounding=ROUND_HALF_UP
    )


# ============================
# 输入数据验证
# ============================

def validate_inputs(
    amount_gbp,
    exchange_rate,
    fixed_fee_gbp,
    percentage_fee,
    receiver_fee_cny
):

    amount = to_decimal(
        amount_gbp,
        "换汇本金"
    )

    rate = to_decimal(
        exchange_rate,
        "参考汇率"
    )

    fixed = to_decimal(
        fixed_fee_gbp,
        "固定手续费"
    )

    percent = to_decimal(
        percentage_fee,
        "比例手续费"
    )

    receiver = to_decimal(
        receiver_fee_cny,
        "收款方费用"
    )

    if amount <= 0:

        raise ValueError(
            "换汇本金必须大于0"
        )

    if rate <= 0:

        raise ValueError(
            "参考汇率必须大于0"
        )

    if fixed < 0:

        raise ValueError(
            "固定手续费不能为负数"
        )

    if percent < 0 or percent > 100:

        raise ValueError(
            "比例手续费必须在0至100之间"
        )

    if receiver < 0:

        raise ValueError(
            "收款方费用不能为负数"
        )

    return (
        amount,
        rate,
        fixed,
        percent,
        receiver
    )


# ============================
# GBP → CNY 换汇成本计算
# ============================

def calculate_exchange_cost(
    amount_gbp,
    exchange_rate,
    fixed_fee_gbp=None,
    percentage_fee=None,
    receiver_fee_cny=None
):

    (
        amount,
        rate,
        fixed,
        percent,
        receiver

    ) = validate_inputs(
        amount_gbp,
        exchange_rate,
        fixed_fee_gbp,
        percentage_fee,
        receiver_fee_cny
    )

    # 未扣除手续费的兑换金额

    gross_cny = amount * rate

    # 比例手续费

    percentage_fee_gbp = (
        amount * percent
        / Decimal("100")
    )

    # 英镑手续费合计

    total_fee_gbp = (
        fixed + percentage_fee_gbp
    )

    # 实际参与兑换的本金

    convertible_gbp = (
        amount - total_fee_gbp
    )

    if convertible_gbp <= 0:

        raise ValueError(
            "英镑手续费不能等于或超过换汇本金"
        )

    # 扣除英镑手续费后的人民币金额

    converted_cny = (
        convertible_gbp * rate
    )

    # 最终净到账人民币

    net_cny = (
        converted_cny - receiver
    )

    if net_cny < 0:

        raise ValueError(
            "收款方费用超过可到账金额"
        )

    # 英镑手续费折合人民币

    gbp_fee_in_cny = (
        total_fee_gbp * rate
    )

    # 综合手续费成本

    total_cost_cny = (
        gbp_fee_in_cny + receiver
    )

    # 有效换汇汇率

    effective_rate = (
        net_cny / amount
    )

    # 综合费用率

    cost_percent = (
        total_cost_cny
        / gross_cny
        * Decimal("100")
    )

    # 有效汇率损失

    rate_loss = (
        rate - effective_rate
    )

    # 保留完整精度用于内部比较

    result = {
        "换汇方向": "GBP → CNY",
        "换汇本金GBP": amount,
        "参考汇率": rate,
        "固定手续费GBP": fixed,
        "比例手续费百分比": percent,
        "比例手续费GBP": percentage_fee_gbp,
        "英镑手续费合计": total_fee_gbp,
        "实际兑换本金GBP": convertible_gbp,
        "未扣费金额CNY": gross_cny,
        "英镑手续费折合CNY": gbp_fee_in_cny,
        "收款方费用CNY": receiver,
        "综合费用CNY": total_cost_cny,
        "净到账CNY": net_cny,
        "有效汇率": effective_rate,
        "汇率损失": rate_loss,
        "综合费用率": cost_percent,
        "费用扣除方式": "从换汇本金扣除",
        "费用来源": "用户手动输入",
        "结果性质": "情景估算"
    }

    return result


# ============================
# 计算结果格式化
# ============================

def format_result(result):

    formatted = dict(result)

    rate_fields = [
        "参考汇率",
        "有效汇率",
        "汇率损失"
    ]

    percent_fields = [
        "比例手续费百分比",
        "综合费用率"
    ]

    for key, value in result.items():

        if not isinstance(value, Decimal):

            continue

        if key in rate_fields:

            formatted[key] = float(
                round_rate(value)
            )

        elif key in percent_fields:

            formatted[key] = float(
                round_percent(value)
            )

        else:

            formatted[key] = float(
                round_money(value)
            )

    return formatted


# ============================
# 多方案换汇成本比较
# ============================

def compare_cost_scenarios(
    amount_gbp,
    scenarios
):

    results = []

    errors = {}

    for index, scenario in enumerate(
        scenarios,
        start=1
    ):

        name = scenario.get(
            "方案名称",
            f"方案{index}"
        )

        try:

            result = calculate_exchange_cost(
                amount_gbp=amount_gbp,

                exchange_rate=scenario.get(
                    "参考汇率"
                ),

                fixed_fee_gbp=scenario.get(
                    "固定手续费GBP"
                ),

                percentage_fee=scenario.get(
                    "比例手续费百分比"
                ),

                receiver_fee_cny=scenario.get(
                    "收款方费用CNY"
                )
            )

            result["方案名称"] = name

            results.append(result)

        except (
            ValueError,
            InvalidOperation
        ) as error:

            errors[f"{index}. {name}"] = str(
                error
            )

    # 按净到账金额从高到低排序
    # 使用未四舍五入的金额进行比较

    results.sort(
        key=lambda item: item["净到账CNY"],
        reverse=True
    )

    if results:

        best_net = results[0]["净到账CNY"]

        for index, result in enumerate(
            results,
            start=1
        ):

            result["排名"] = index

            result["与首位净到账差额CNY"] = (
                best_net - result["净到账CNY"]
            )

    return results, errors


# ============================
# 独立测试
# ============================

if __name__ == "__main__":

    print(
        "\n========== 换汇成本引擎测试 ==========\n"
    )

    # 测试1：零手续费

    result = calculate_exchange_cost(
        10000,
        8.6875,
        0,
        0,
        0
    )

    assert result["净到账CNY"] == Decimal(
        "86875"
    )

    assert result["有效汇率"] == Decimal(
        "8.6875"
    )

    print("测试1：零手续费计算 PASS")


    # 测试2：固定手续费

    result = calculate_exchange_cost(
        10000,
        8.6875,
        10,
        0,
        0
    )

    assert round_money(
        result["净到账CNY"]
    ) == Decimal("86788.13")

    print("测试2：固定手续费计算 PASS")


    # 测试3：比例手续费

    result = calculate_exchange_cost(
        10000,
        8.6875,
        0,
        0.2,
        0
    )

    assert result["比例手续费GBP"] == Decimal(
        "20"
    )

    assert result["净到账CNY"] == Decimal(
        "86701.25"
    )

    print("测试3：比例手续费计算 PASS")


    # 测试4：组合手续费

    result = calculate_exchange_cost(
        10000,
        8.6875,
        10,
        0.2,
        0
    )

    assert result["英镑手续费合计"] == Decimal(
        "30"
    )

    assert round_money(
        result["净到账CNY"]
    ) == Decimal("86614.38")

    print("测试4：组合手续费计算 PASS")


    # 测试5：收款方费用

    result = calculate_exchange_cost(
        10000,
        8.6875,
        10,
        0.2,
        50
    )

    assert round_money(
        result["净到账CNY"]
    ) == Decimal("86564.38")

    print("测试5：收款方费用计算 PASS")


    # 测试6：有效汇率

    result = calculate_exchange_cost(
        10000,
        8.6875,
        10,
        0.2,
        0
    )

    assert round_rate(
        result["有效汇率"]
    ) == Decimal("8.66144")

    print("测试6：有效汇率计算 PASS")


    # 测试7：费用未知拦截

    try:

        calculate_exchange_cost(
            10000,
            8.6875
        )

    except ValueError:

        print("测试7：费用未知拦截 PASS")

    else:

        raise AssertionError(
            "未知费用未被拦截"
        )


    # 测试8：负数金额拦截

    try:

        calculate_exchange_cost(
            -100,
            8.6875,
            0,
            0,
            0
        )

    except ValueError:

        print("测试8：负数金额拦截 PASS")

    else:

        raise AssertionError(
            "负数金额未被拦截"
        )


    # 测试9：手续费超过本金

    try:

        calculate_exchange_cost(
            100,
            8.6875,
            150,
            0,
            0
        )

    except ValueError:

        print("测试9：超额手续费拦截 PASS")

    else:

        raise AssertionError(
            "超额手续费未被拦截"
        )


    # 测试10：多方案净到账排序

    scenarios = [
        {
            "方案名称": "模拟银行A",
            "参考汇率": 8.69,
            "固定手续费GBP": 20,
            "比例手续费百分比": 0.2,
            "收款方费用CNY": 0
        },
        {
            "方案名称": "模拟银行B",
            "参考汇率": 8.67,
            "固定手续费GBP": 0,
            "比例手续费百分比": 0,
            "收款方费用CNY": 0
        }
    ]

    results, errors = compare_cost_scenarios(
        10000,
        scenarios
    )

    assert not errors

    assert results[0]["方案名称"] == "模拟银行B"

    print("测试10：净到账金额排序 PASS")


    # 测试11：非有限数字拦截

    try:

        calculate_exchange_cost(
            float("nan"),
            8.6875,
            0,
            0,
            0
        )

    except ValueError:

        print("测试11：异常数字拦截 PASS")

    else:

        raise AssertionError(
            "异常数字未被拦截"
        )


    # 测试12：收款费用超过到账金额

    try:

        calculate_exchange_cost(
            100,
            8.6875,
            0,
            0,
            1000
        )

    except ValueError:

        print("测试12：超额收款费用拦截 PASS")

    else:

        raise AssertionError(
            "超额收款费用未被拦截"
        )


    print("\n测试通过：12/12")


    # 输出完整计算示例

    example = calculate_exchange_cost(
        amount_gbp=10000,
        exchange_rate=8.6875,
        fixed_fee_gbp=10,
        percentage_fee=0.2,
        receiver_fee_cny=0
    )

    print(
        "\n========== 完整换汇成本示例 ==========\n"
    )

    for key, value in format_result(
        example
    ).items():

        print(f"{key}: {value}")


    print(
        "\n========== 多方案比较示例 ==========\n"
    )

    for result in results:

        formatted = format_result(result)

        print(
            f"排名：{formatted['排名']} | "
            f"方案：{formatted['方案名称']} | "
            f"净到账："
            f"{formatted['净到账CNY']:.2f}元 | "
            f"有效汇率："
            f"{formatted['有效汇率']:.5f}"
        )
