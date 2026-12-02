
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

CITIC_URL = (
    "https://www.citicbank.com/common/"
    "financialnews/news/201606/"
    "t20160608_2145.html"
)

CIB_URL = (
    "https://personalbank.cib.com.cn/"
    "pers/main/pubinfo/ifxQuotationQuery.do"
)


def beijing_now():
    return datetime.now(
        ZoneInfo("Asia/Shanghai")
    ).strftime("%Y-%m-%d %H:%M:%S")


def make_rate(bank, buy, sell, cash_buy,
              cash_sell, quote_time, source, status):

    if not 0 < buy <= sell:
        raise ValueError("买卖价格异常")

    return {
        "银行": bank,
        "现汇买入价": round(buy, 5),
        "现汇卖出价": round(sell, 5),
        "现钞买入价": cash_buy,
        "现钞卖出价": cash_sell,
        "报价时间": quote_time,
        "采集时间": beijing_now(),
        "数据来源": source,
        "状态": status
    }


def collect_citic():

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        try:

            page = browser.new_page(
                locale="zh-CN",
                timezone_id="Asia/Shanghai"
            )

            response = page.goto(
                CITIC_URL,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if response and response.status >= 400:
                raise RuntimeError(
                    f"HTTP {response.status}"
                )

            page.wait_for_timeout(5000)

            for frame in page.frames:

                body = frame.locator("body").inner_text(
                    timeout=5000
                )

                if not all(
                    word in body for word in [
                        "客户结汇价",
                        "客户购汇价"
                    ]
                ):
                    continue

                if not re.search(
                    r"每\s*100\s*(单元|单位)", body
                ):
                    continue

                for row in frame.locator("tr").all():

                    text = row.inner_text(
                        timeout=3000
                    ).strip()

                    match = re.fullmatch(
                        r"英镑\s+"
                        r"(\d+(?:\.\d+)?)\s+"
                        r"(\d+(?:\.\d+)?)\s+"
                        r"(\d{2}:\d{2}:\d{2})",
                        text
                    )

                    if not match:
                        continue

                    return make_rate(
                        "中信银行",
                        float(match.group(1)) / 100,
                        float(match.group(2)) / 100,
                        None,
                        None,
                        match.group(3),
                        frame.url,
                        "参考报价·报价日期及交易类型待核实"
                    )

            raise RuntimeError("未找到中信银行英镑报价")

        finally:
            browser.close()


def collect_cib():

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        try:

            page = browser.new_page(
                locale="zh-CN",
                timezone_id="Asia/Shanghai"
            )

            response = page.goto(
                CIB_URL,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if response and response.status >= 400:
                raise RuntimeError(
                    f"HTTP {response.status}"
                )

            gbp_row = page.locator("tr").filter(
                has=page.get_by_text("GBP", exact=True)
            )

            gbp_row.first.wait_for(
                state="visible",
                timeout=30000
            )

            headers = [
                h.strip()
                for h in page.locator("th").all_inner_texts()
                if h.strip()
            ]

            print("兴业银行表头：", headers)

            expected = [
                "货币名称",
                "货币符号",
                "货币单位",
                "现汇买入价格",
                "现汇卖出价格",
                "现钞买入价格",
                "现钞卖出价格"
            ]

            if headers != expected:
                raise RuntimeError("兴业银行表头需要重新核实")

            for row in gbp_row.all():

                cells = [
                    c.strip()
                    for c in row.locator("td").all_inner_texts()
                ]

                print("兴业银行候选数据：", cells)

                if len(cells) != 7:
                    continue

                if cells[1].upper() != "GBP":
                    continue

                unit = float(cells[2])

                if unit != 100:
                    raise ValueError(f"报价单位异常：{unit}")

                buy = float(cells[3]) / unit
                sell = float(cells[4]) / unit
                cash_buy = round(float(cells[5]) / unit, 5)
                cash_sell = round(float(cells[6]) / unit, 5)

                if not 0 < cash_buy <= cash_sell:
                    raise ValueError("现钞报价异常")

                return make_rate(
                    "兴业银行",
                    buy,
                    sell,
                    cash_buy,
                    cash_sell,
                    None,
                    page.url,
                    "参考报价·报价时效待核实"
                )

            raise RuntimeError("未找到兴业银行有效英镑报价")

        finally:
            browser.close()


if __name__ == "__main__":

    collectors = {
        "中信银行": collect_citic,
        "兴业银行": collect_cib
    }

    success = 0

    for bank, collector in collectors.items():

        print("\n" + "=" * 50)
        print("正在采集：", bank)
        print("=" * 50)

        try:

            rate = collector()

            for key, value in rate.items():
                print(f"{key}：{value}")

            success += 1

        except Exception as e:

            print(f"采集失败：{e}")

    print("\n========== 测试结果 ==========")
    print(f"成功采集：{success}/2 家银行")
