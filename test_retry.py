
from rates_service import collect_with_retry
from rate_cache import now_china


attempts = 0


def mock_collector():

    global attempts

    attempts += 1

    if attempts == 1:

        raise RuntimeError(
            "模拟首次网络请求失败"
        )

    time_text = now_china().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    return {
        "银行": "测试银行",
        "现汇买入价": 8.68,
        "现汇卖出价": 8.75,
        "现钞买入价": None,
        "现钞卖出价": None,
        "报价时间": time_text,
        "采集时间": time_text,
        "数据来源": "模拟测试",
        "状态": "采集成功"
    }


result = collect_with_retry(
    "测试银行",
    mock_collector
)

assert attempts == 2

assert result["采集次数"] == 2

assert result["本次采集状态"] == "重试成功"

assert result["是否缓存"] is False

print("\n========== 自动重试测试 ==========")

print("实际请求次数：", attempts)

print("最终采集状态：", result["本次采集状态"])

print("返回报价：", result["现汇买入价"])

print("自动重试测试：PASS")
