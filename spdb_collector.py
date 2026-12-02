
import json
import math
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright


BANK_NAME = "浦发银行"

BANK_URL = (
    "https://www.spdb.com.cn/wh_pj/index.shtml"
)

CHINA_TZ = ZoneInfo("Asia/Shanghai")


def find_gbp_records(data):

    records = []

    if isinstance(data, dict):

        currency = str(
            data.get("CurrencyName", "")
        ).strip()

        if currency == "英镑 GBP":

            required = [
                "BuyPrc",
                "SellPrc",
                "CashBuyPrc",
                "CashSellPrc",
                "ExgRtUnt",
                "CREATE_DATE"
            ]

            if all(
                key in data for key in required
            ):

                records.append(data)

        for value in data.values():

            if isinstance(value, (dict, list)):

                records.extend(
                    find_gbp_records(value)
                )

    elif isinstance(data, list):

        for item in data:

            records.extend(
                find_gbp_records(item)
            )

    return records


def parse_quote_time(value):

    return datetime.strptime(
        str(value).strip(),
        "%Y.%m.%d %H:%M:%S"
    ).replace(tzinfo=CHINA_TZ)


def parse_record(record):

    unit = float(record["ExgRtUnt"])

    if unit != 100:

        raise ValueError(
            f"浦发银行报价单位异常：{unit}"
        )

    buy = float(record["BuyPrc"]) / unit
    sell = float(record["SellPrc"]) / unit

    cash_buy = (
        float(record["CashBuyPrc"]) / unit
    )

    cash_sell = (
        float(record["CashSellPrc"]) / unit
    )

    values = [
        buy, sell, cash_buy, cash_sell
    ]

    if not all(
        math.isfinite(v) and v > 0
        for v in values
    ):

        raise ValueError("浦发银行报价数值异常")

    if buy > sell:

        raise ValueError("现汇买卖价格异常")

    if cash_buy > cash_sell:

        raise ValueError("现钞买卖价格异常")

    quote_time = parse_quote_time(
        record["CREATE_DATE"]
    )

    collected_time = datetime.now(CHINA_TZ)

    age_seconds = (
        collected_time - quote_time
    ).total_seconds()

    if age_seconds < -60:

        status = "参考报价·报价时间异常"

    elif age_seconds > 1800:

        status = "参考报价·报价超过30分钟"

    else:

        status = "参考报价·时区及时效规则待核实"

    return {
        "银行": BANK_NAME,
        "现汇买入价": round(buy, 5),
        "现汇卖出价": round(sell, 5),
        "现钞买入价": round(cash_buy, 5),
        "现钞卖出价": round(cash_sell, 5),
        "报价时间": quote_time.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "采集时间": collected_time.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "数据来源": BANK_URL,
        "状态": status
    }


def collect_spdb():

    records = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True
        )

        try:

            page = browser.new_page(
                locale="zh-CN",
                timezone_id="Asia/Shanghai"
            )

            def handle_response(response):

                try:

                    if response.status != 200:
                        return

                    if "/api/search" not in response.url:
                        return

                    if response.request.method != "POST":
                        return

                    body = response.text()

                    data = json.loads(body)

                    found = find_gbp_records(data)

                    records.extend(found)

                except Exception:

                    pass

            page.on(
                "response",
                handle_response
            )

            response = page.goto(
                BANK_URL,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if response and response.status >= 400:

                raise RuntimeError(
                    f"HTTP {response.status}"
                )

            for _ in range(40):

                page.wait_for_timeout(500)

                if records:
                    break

            if not records:

                raise RuntimeError(
                    "浦发银行接口未返回完整英镑报价"
                )

            valid_records = []

            for record in records:

                try:

                    result = parse_record(record)

                    valid_records.append(result)

                except Exception:

                    continue

            if not valid_records:

                raise RuntimeError(
                    "浦发银行报价未通过有效性检查"
                )

            latest = max(
                valid_records,
                key=lambda item: item["报价时间"]
            )

            return latest

        finally:

            browser.close()


if __name__ == "__main__":

    print("=" * 50)
    print("正在采集：浦发银行")
    print("=" * 50)

    try:

        rate = collect_spdb()

        for key, value in rate.items():

            print(f"{key}：{value}")

        print("\n浦发银行采集成功")

    except Exception as e:

        print(f"\n采集失败：{e}")
