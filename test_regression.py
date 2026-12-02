
import sys
import math
import sqlite3
import subprocess
import py_compile

from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from tempfile import TemporaryDirectory
from decimal import Decimal


ROOT = Path(__file__).parent

CHINA_TZ = ZoneInfo("Asia/Shanghai")

PASSED = []
FAILED = []


# ============================
# 通用测试工具
# ============================

def run_test(name, function):

    try:

        function()

        PASSED.append(name)

        print(f"[PASS] {name}")

    except Exception as error:

        FAILED.append(
            (name, str(error))
        )

        print(f"[FAIL] {name}: {error}")


# ============================
# 1. 核心文件完整性
# ============================

REQUIRED_FILES = [
    "app.py",
    "collectors.py",
    "browser_collectors.py",
    "abc_collector.py",
    "psbc_collector.py",
    "bocom_collector.py",
    "new_bank_collectors.py",
    "extra_bank_collectors.py",
    "spdb_collector.py",
    "digital_bank_collectors.py",
    "rates_service.py",
    "data_quality.py",
    "rate_cache.py",
    "comparison_service.py",
    "cost_calculator.py",
    "digital_rate_cache.py",
    "database.py",
    "quality_panel.py",
    "cost_panel.py",
    "history_panel.py",
    "alert_panel.py",
    "digital_bank_panel.py"
]


def test_files():

    missing = [
        name
        for name in REQUIRED_FILES
        if not (ROOT / name).is_file()
    ]

    assert not missing, (
        f"缺少文件: {missing}"
    )


# ============================
# 2. Python语法检查
# ============================

def test_syntax():

    for name in REQUIRED_FILES:

        py_compile.compile(
            str(ROOT / name),
            doraise=True
        )


# ============================
# 3. 核心模块导入
# ============================

def test_imports():

    from rates_service import get_live_rates
    from data_quality import evaluate_rate
    from rate_cache import merge_with_cache
    from comparison_service import build_ranking
    from cost_calculator import calculate_exchange_cost
    from digital_rate_cache import merge_digital_rates
    from quality_panel import render_quality_panel
    from cost_panel import render_cost_panel
    from digital_bank_panel import render_digital_banks
    from history_panel import render_history
    from alert_panel import render_alert


# ============================
# 4. 金融机构配置
# ============================

def test_institutions():

    from rates_service import (
        BANK_COLLECTORS,
        BANK_COUNT,
        DIGITAL_BANKS,
        TOTAL_INSTITUTIONS
    )

    assert len(BANK_COLLECTORS) == 12

    assert BANK_COUNT == 12

    assert set(DIGITAL_BANKS) == {
        "Monzo",
        "Revolut"
    }

    assert TOTAL_INSTITUTIONS == 14


# ============================
# 模拟银行报价
# ============================

def make_rate(
    bank="中国银行",
    buy=8.68,
    sell=8.75,
    minutes_ago=0,
    cached=False
):

    now = datetime.now(CHINA_TZ)

    return {
        "银行": bank,
        "现汇买入价": buy,
        "现汇卖出价": sell,
        "现钞买入价": None,
        "现钞卖出价": None,
        "报价时间": (
            now - timedelta(
                minutes=minutes_ago
            )
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "采集时间": now.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "状态": "采集成功",
        "是否缓存": cached
    }


# ============================
# 5. 数据质量规则
# ============================

def test_quality():

    from data_quality import evaluate_rate

    fresh = evaluate_rate(
        make_rate()
    )

    assert fresh["数值有效"]

    assert fresh["允许严格比价"]

    delayed = evaluate_rate(
        make_rate(minutes_ago=120)
    )

    assert not delayed["允许严格比价"]

    expired = evaluate_rate(
        make_rate(minutes_ago=1500)
    )

    assert expired["报价时效"] == "过期报价"

    invalid = evaluate_rate(
        make_rate(buy=999)
    )

    assert not invalid["数值有效"]

    cached = evaluate_rate(
        make_rate(cached=True)
    )

    assert not cached["允许严格比价"]


# ============================
# 6. 双模式比价
# ============================

def test_comparison():

    from comparison_service import (
        STRICT_MODE,
        REFERENCE_MODE,
        select_comparable_rates
    )

    rates = [
        make_rate("中国银行"),
        make_rate(
            "农业银行",
            minutes_ago=120
        ),
        make_rate(
            "招商银行",
            cached=True
        ),
        make_rate(
            "工商银行"
        )
    ]

    strict = select_comparable_rates(
        rates,
        STRICT_MODE
    )

    reference = select_comparable_rates(
        rates,
        REFERENCE_MODE
    )

    assert len(strict) == 1

    assert len(reference) == 2

    assert strict[0]["银行"] == "中国银行"


# ============================
# 7. 双方向排序
# ============================

def test_ranking():

    from comparison_service import build_ranking

    rates = [
        make_rate(
            "中国银行",
            buy=8.68,
            sell=8.75
        ),
        make_rate(
            "农业银行",
            buy=8.69,
            sell=8.76
        )
    ]

    sell_ranking = build_ranking(
        rates,
        is_sell=True
    )

    buy_ranking = build_ranking(
        rates,
        is_sell=False
    )

    assert (
        sell_ranking[0]["银行"]
        == "农业银行"
    )

    assert (
        buy_ranking[0]["银行"]
        == "中国银行"
    )


# ============================
# 8. 银行缓存恢复
# ============================

def test_bank_cache():

    from rate_cache import (
        update_cache,
        merge_with_cache
    )

    with TemporaryDirectory() as directory:

        path = (
            Path(directory)
            / "bank_cache.json"
        )

        rate = make_rate()

        assert update_cache(
            [rate],
            path
        ) == 1

        merged, recovered = (
            merge_with_cache(
                [],
                {
                    "中国银行":
                    "模拟网络故障"
                },
                path
            )
        )

        assert len(merged) == 1

        assert merged[0]["是否缓存"]

        assert recovered == ["中国银行"]

        assert (
            merged[0]["采集时间"]
            == rate["采集时间"]
        )


# ============================
# 9. 采集重试机制
# ============================

def test_retry():

    from rates_service import collect_with_retry

    calls = {"count": 0}

    def mock_collector():

        calls["count"] += 1

        if calls["count"] == 1:

            raise RuntimeError(
                "模拟首次采集失败"
            )

        return make_rate()

    rate = collect_with_retry(
        "中国银行",
        mock_collector,
        max_retries=1,
        retry_delay=0
    )

    assert calls["count"] == 2

    assert rate["采集次数"] == 2

    assert (
        rate["本次采集状态"]
        == "重试成功"
    )


# ============================
# 10. 成本计算引擎
# ============================

def test_cost():

    from cost_calculator import (
        calculate_exchange_cost,
        round_money
    )

    result = calculate_exchange_cost(
        10000,
        8.6875,
        10,
        0.2,
        0
    )

    assert round_money(
        result["净到账CNY"]
    ) == Decimal("86614.38")

    assert (
        result["英镑手续费合计"]
        == Decimal("30")
    )


# ============================
# 11. 未知费用拦截
# ============================

def test_unknown_fee():

    from cost_calculator import (
        calculate_exchange_cost
    )

    try:

        calculate_exchange_cost(
            10000,
            8.6875
        )

    except ValueError:

        return

    raise AssertionError(
        "未知费用未被正确拦截"
    )


# ============================
# 12. 历史记录与提醒隔离
# ============================

def test_history_alert_rules():

    from comparison_service import (
        select_history_rates,
        select_alert_rates
    )

    rates = [
        make_rate("中国银行"),
        make_rate(
            "农业银行",
            minutes_ago=120
        ),
        make_rate(
            "招商银行",
            cached=True
        )
    ]

    history = select_history_rates(
        rates
    )

    alerts = select_alert_rates(
        rates
    )

    assert len(history) == 1

    assert len(alerts) == 1

    assert history[0]["银行"] == "中国银行"

    assert alerts[0]["银行"] == "中国银行"


# ============================
# 13. Revolut缓存回归测试
# ============================

def test_digital_cache():

    result = subprocess.run(
        [
            sys.executable,
            str(
                ROOT / "digital_rate_cache.py"
            )
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60
    )

    assert result.returncode == 0, (
        result.stderr
    )

    assert (
        "测试通过：12/12"
        in result.stdout
    )


# ============================
# 14. 数据库完整性
# ============================

def test_database():

    path = ROOT / "rates.db"

    assert path.is_file(), (
        "历史数据库不存在"
    )

    connection = sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True
    )

    try:

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        assert integrity == "ok"

        count = connection.execute(
            "SELECT COUNT(*) FROM exchange_rates"
        ).fetchone()[0]

        print(
            f"    历史记录数量：{count}"
        )

    finally:

        connection.close()


# ============================
# 15. 数据质量监控指标
# ============================

def test_quality_metrics():

    from quality_panel import (
        build_quality_report,
        calculate_metrics
    )

    rates = [
        make_rate("中国银行"),
        make_rate(
            "农业银行",
            cached=True
        )
    ]

    errors = {
        "农业银行": "模拟故障",
        "招商银行": "模拟故障"
    }

    report = build_quality_report(
        rates,
        errors,
        bank_names=[
            "中国银行",
            "农业银行",
            "招商银行"
        ]
    )

    metrics = calculate_metrics(
        report
    )

    assert metrics["银行总数"] == 3

    assert metrics["采集成功"] == 1

    assert metrics["采集失败"] == 2

    assert metrics["缓存恢复"] == 1

    assert metrics["报价覆盖"] == 2

    assert metrics["严格比价"] == 1


# ============================
# 运行所有测试
# ============================

if __name__ == "__main__":

    print(
        "\n========== GBP Monitor V2.4 =========="
    )

    print("整体自动化回归测试\n")

    tests = [
        ("核心文件完整性", test_files),
        ("Python语法检查", test_syntax),
        ("核心模块导入", test_imports),
        ("14家金融机构配置", test_institutions),
        ("数据质量规则", test_quality),
        ("双模式比价", test_comparison),
        ("双方向汇率排序", test_ranking),
        ("传统银行缓存恢复", test_bank_cache),
        ("采集重试机制", test_retry),
        ("换汇成本计算", test_cost),
        ("未知费用拦截", test_unknown_fee),
        ("历史与提醒隔离", test_history_alert_rules),
        ("Revolut缓存容错", test_digital_cache),
        ("历史数据库完整性", test_database),
        ("数据质量监控指标", test_quality_metrics)
    ]

    for name, function in tests:

        run_test(
            name,
            function
        )

    total = len(tests)

    print(
        "\n========== 回归测试报告 =========="
    )

    print(f"测试总数：{total}")

    print(f"通过数量：{len(PASSED)}")

    print(f"失败数量：{len(FAILED)}")

    print(
        f"通过率："
        f"{len(PASSED) / total * 100:.2f}%"
    )

    if FAILED:

        print("\n失败项目：")

        for name, error in FAILED:

            print(f"- {name}: {error}")

        sys.exit(1)

    print(
        "\nV2.4自动化回归测试全部通过！"
    )
