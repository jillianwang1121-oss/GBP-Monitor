
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = "https://www.psbc.com/cn/common/bjfw/whpjcx/"


def collect_psbc():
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
                timeout=20000
            )

            text = row.inner_text()
            print("邮储银行原始报价:", text)

            pattern = (
                r"英镑\s+"
                r"(\d+\.\d+)\s+"
                r"(\d+\.\d+)\s+"
                r"(\d+\.\d+)\s+"
                r"(\d+\.\d+)\s+"
                r"(\d{4}[-/]\d{2}[-/]\d{2})\s+"
                r"(\d{2}:\d{2}:\d{2})"
            )

            match = re.search(pattern, text)

            if not match:
                raise ValueError(
                    "无法解析邮储银行英镑报价"
                )

            values = [
                round(float(match.group(i)) / 100, 5)
                for i in range(1, 5)
            ]

            buy, cash_buy, sell, cash_sell = values

            if not (0 < buy <= sell):
                raise ValueError("邮储银行报价异常")

            quote_time = (
                match.group(5) + " " + match.group(6)
            )

            collected_at = datetime.now(
                ZoneInfo("Asia/Shanghai")
            ).strftime("%Y-%m-%d %H:%M:%S")

            return {
                "银行": "邮储银行",
                "现汇买入价": buy,
                "现钞买入价": cash_buy,
                "现汇卖出价": sell,
                "现钞卖出价": cash_sell,
                "报价时间": quote_time,
                "采集时间": collected_at,
                "数据来源": URL,
                "状态": "采集成功"
            }

        finally:
            browser.close()


if __name__ == "__main__":
    print(collect_psbc())
