
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright


URL = "https://ewealth.abchina.com/ForeignExchange/ListPrice/"


def collect_abc():

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()

            page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=30000
            )

            row = page.locator("tr").filter(
                has_text="英镑"
            ).first

            row.wait_for(
                state="visible",
                timeout=15000
            )

            cells = row.locator(
                "td"
            ).all_inner_texts()

            numbers = []

            for cell in cells:
                value = cell.strip().replace(",", "")

                if re.fullmatch(
                    r"\d+(\.\d+)?", value
                ):
                    numbers.append(float(value))

            if len(numbers) != 3:
                raise ValueError(
                    f"农行报价字段异常：{cells}"
                )

            buy_rate = numbers[0] / 100
            sell_rate = numbers[1] / 100
            cash_buy = numbers[2] / 100

            if not 0 < buy_rate <= sell_rate:
                raise ValueError("农行汇率数据异常")

            body = page.locator("body").inner_text()

            match = re.search(
                r"结售汇牌价更新时间\s*[:：]?\s*"
                r"(\d{4}-\d{2}-\d{2}\s+"
                r"\d{2}:\d{2}:\d{2})",
                body
            )

            quote_time = (
                match.group(1)
                if match else None
            )

            collected_at = datetime.now(
                ZoneInfo("Asia/Shanghai")
            ).strftime("%Y-%m-%d %H:%M:%S")

            return {
                "银行": "农业银行",
                "现汇买入价": round(buy_rate, 5),
                "现钞买入价": round(cash_buy, 5),
                "现汇卖出价": round(sell_rate, 5),
                "现钞卖出价": None,
                "报价时间": quote_time,
                "采集时间": collected_at,
                "数据来源": URL,
                "状态": "采集成功"
            }

        finally:
            browser.close()


if __name__ == "__main__":

    try:
        result = collect_abc()

        print("农业银行采集成功\n")

        for key, value in result.items():
            print(f"{key}: {value}")

    except Exception as e:
        print("农业银行采集失败：", str(e))
