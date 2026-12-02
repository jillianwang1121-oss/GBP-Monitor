
import time

from concurrent.futures import (
    ThreadPoolExecutor,
    as_completed
)

from collectors import get_all_rates
from browser_collectors import collect_browser_rate
from abc_collector import collect_abc
from psbc_collector import collect_psbc
from bocom_collector import collect_bocom
from spdb_collector import collect_spdb

from new_bank_collectors import (
    collect_icbc,
    collect_pingan,
    collect_hsbc
)

from extra_bank_collectors import (
    collect_citic,
    collect_cib
)

from data_quality import (
    evaluate_rate,
    parse_number,
    MAX_SPREAD_PERCENT
)

from rate_cache import merge_with_cache


# ============================
# 采集系统配置
# ============================

MAX_WORKERS = 4

MAX_RETRIES = 1

RETRY_DELAY = 2


# ============================
# 原有银行采集函数
# ============================

def collect_boc():

    rates, errors = get_all_rates()

    for rate in rates:

        if rate["银行"] == "中国银行":

            return rate

    raise RuntimeError(
        errors.get(
            "中国银行",
            "中国银行采集失败"
        )
    )


def collect_cmb():

    return collect_browser_rate(
        "招商银行",
        "https://fx.cmbchina.com/hq/"
    )


def collect_ccb():

    return collect_browser_rate(
        "建设银行",
        "https://www2.ccb.cn/chn/forex/exchange-quotations.shtml"
    )


# ============================
# 银行数据源配置
# ============================

BANK_COLLECTORS = {
    "中国银行": collect_boc,
    "招商银行": collect_cmb,
    "建设银行": collect_ccb,
    "农业银行": collect_abc,
    "邮储银行": collect_psbc,
    "交通银行": collect_bocom,
    "工商银行": collect_icbc,
    "平安银行": collect_pingan,
    "汇丰银行": collect_hsbc,
    "中信银行": collect_citic,
    "兴业银行": collect_cib,
    "浦发银行": collect_spdb
}

BANK_COUNT = len(BANK_COLLECTORS)

PENDING_BANKS = []

TARGET_BANK_COUNT = BANK_COUNT

DIGITAL_BANKS = [
    "Monzo",
    "Revolut"
]

TOTAL_INSTITUTIONS = (
    BANK_COUNT + len(DIGITAL_BANKS)
)


# ============================
# 数据标准化
# ============================

def normalize_rate(bank, rate):

    if not isinstance(rate, dict):

        raise ValueError(
            "采集结果不是有效字典"
        )

    rate = dict(rate)

    if rate.get("银行") != bank:

        raise ValueError(
            "返回银行名称与请求不一致"
        )

    for key in [
        "现汇买入价",
        "现汇卖出价",
        "现钞买入价",
        "现钞卖出价"
    ]:

        value = parse_number(
            rate.get(key)
        )

        rate[key] = (
            round(value, 5)
            if value is not None
            else None
        )

    # 非必要字段缺失时保留为空

    rate.setdefault("报价时间", None)
    rate.setdefault("采集时间", None)
    rate.setdefault("数据来源", None)

    rate.setdefault(
        "状态",
        "参考报价·原始状态待核实"
    )

    rate["是否缓存"] = False

    quality = evaluate_rate(rate)

    if not quality["数值有效"]:

        raise ValueError(
            quality["问题说明"]
        )

    spread = quality["价差百分比"]

    if (
        spread is not None
        and spread > MAX_SPREAD_PERCENT
    ):

        raise ValueError(
            "买卖价差超过预设阈值"
        )

    # 保留原有状态，但拦截明显异常

    if quality["报价时效"] == "时间异常":

        raise ValueError(
            "报价时间异常"
        )

    # 将过期报价明确标记
    # 防止原有网页误将其纳入排名

    if quality["报价时效"] == "过期报价":

        rate["状态"] = (
            str(rate["状态"])
            + "·过期报价"
        )

    # 记录质量检测结果

    rate["数据质量"] = quality["数据质量"]

    rate["报价时效"] = quality["报价时效"]

    rate["报价延迟分钟"] = quality[
        "报价延迟分钟"
    ]

    rate["价差百分比"] = quality[
        "价差百分比"
    ]

    rate["允许严格比价"] = quality[
        "允许严格比价"
    ]

    rate["问题说明"] = quality[
        "问题说明"
    ]

    return rate


# ============================
# 单家银行失败重试
# ============================

def collect_with_retry(
    bank,
    collector,
    max_retries=MAX_RETRIES,
    retry_delay=RETRY_DELAY
):

    started = time.perf_counter()

    last_error = None

    for attempt in range(
        1,
        max_retries + 2
    ):

        try:

            raw_rate = collector()

            rate = normalize_rate(
                bank,
                raw_rate
            )

            elapsed = (
                time.perf_counter()
                - started
            )

            rate["采集次数"] = attempt

            rate["采集耗时秒"] = round(
                elapsed,
                2
            )

            rate["本次采集状态"] = (
                "首次成功"
                if attempt == 1
                else "重试成功"
            )

            print(
                f"[成功] {bank} | "
                f"第{attempt}次 | "
                f"{elapsed:.2f}秒"
            )

            return rate

        except Exception as error:

            last_error = error

            print(
                f"[失败] {bank} | "
                f"第{attempt}次 | "
                f"{error}"
            )

            if attempt <= max_retries:

                print(
                    f"[重试] {bank} | "
                    f"{retry_delay}秒后重试"
                )

                time.sleep(retry_delay)

    raise RuntimeError(
        f"共尝试{max_retries + 1}次，"
        f"最后错误：{last_error}"
    )


# ============================
# 多银行并发采集
# ============================

def get_live_rates(
    use_cache=True,
    collectors=None
):

    if collectors is None:

        collectors = BANK_COLLECTORS

    results = []

    errors = {}

    started = time.perf_counter()

    print(
        "\n========== 开始银行数据采集 =========="
    )

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as pool:

        tasks = {
            pool.submit(
                collect_with_retry,
                bank,
                collector
            ): bank

            for bank, collector
            in collectors.items()
        }

        for task in as_completed(tasks):

            bank = tasks[task]

            try:

                rate = task.result()

                results.append(rate)

            except Exception as error:

                errors[bank] = str(error)

    live_count = len(results)

    recovered = []

    # ========================
    # 更新缓存及失败恢复
    # ========================

    if use_cache:

        try:

            results, recovered = (
                merge_with_cache(
                    results,
                    errors
                )
            )

        except Exception as error:

            # 缓存文件异常不影响本次成功报价

            print(
                f"[缓存异常] {error}"
            )

    # ========================
    # 重新检测所有返回数据
    # ========================

    for rate in results:

        quality = evaluate_rate(rate)

        rate["数据质量"] = quality[
            "数据质量"
        ]

        rate["报价时效"] = quality[
            "报价时效"
        ]

        rate["报价延迟分钟"] = quality[
            "报价延迟分钟"
        ]

        rate["价差百分比"] = quality[
            "价差百分比"
        ]

        rate["允许严格比价"] = quality[
            "允许严格比价"
        ]

        rate["问题说明"] = quality[
            "问题说明"
        ]

        if rate.get("是否缓存", False):

            rate["本次采集状态"] = (
                "缓存恢复"
            )

            rate["采集次数"] = (
                MAX_RETRIES + 1
            )

            # 不将历史采集耗时当作本次耗时

            rate["采集耗时秒"] = None

    # 保持银行展示顺序稳定

    bank_order = {
        bank: index
        for index, bank
        in enumerate(collectors)
    }

    results.sort(
        key=lambda rate: bank_order.get(
            rate["银行"],
            999
        )
    )

    elapsed = (
        time.perf_counter()
        - started
    )

    print(
        "\n========== 采集运行报告 =========="
    )

    print(
        "本次采集成功：",
        live_count,
        "/",
        len(collectors)
    )

    print(
        "缓存恢复数量：",
        len(recovered)
    )

    print(
        "最终可展示报价：",
        len(results)
    )

    print(
        "本次采集失败：",
        len(errors)
    )

    print(
        "缓存恢复银行：",
        recovered
    )

    print(
        f"总运行耗时：{elapsed:.2f}秒"
    )

    # 保留原有返回格式
    # 避免影响 app.py

    return results, errors


# ============================
# 独立运行测试
# ============================

if __name__ == "__main__":

    rates, errors = get_live_rates()

    print(
        "\n========== 银行报价 ==========\n"
    )

    for rate in rates:

        print(rate)

    print(
        "\n========== 采集异常 ==========\n"
    )

    for bank, error in errors.items():

        print(bank, error)

    live_rates = [
        rate
        for rate in rates
        if not rate.get(
            "是否缓存",
            False
        )
    ]

    cached_rates = [
        rate
        for rate in rates
        if rate.get(
            "是否缓存",
            False
        )
    ]

    print(
        "\n本次成功采集银行：",
        len(live_rates),
        "/",
        BANK_COUNT
    )

    print(
        "缓存恢复银行：",
        len(cached_rates)
    )

    print(
        "平台覆盖金融机构数量：",
        TOTAL_INSTITUTIONS
    )
