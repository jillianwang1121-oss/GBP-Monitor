
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo
import time

URL = "https://www.bankcomm.com/"


def collect_bocom():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True
        )

        try:
            page = browser.new_page()

            page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=30000
            )

            deadline = time.monotonic() + 15

            while time.monotonic() < deadline:
                for frame in page.frames:
                    try:
                        soup = BeautifulSoup(
                            frame.content(),
                            "html.parser"
                        )
                    except Exception:
                        continue

                    for table in soup.find_all("table"):
                        table_text = table.get_text(
                            " ", strip=True
                        )

                        if (
                            "现汇买入价" not in table_text
                            or "现汇卖出价" not in table_text
                        ):
                            continue

                        for row in table.find_all("tr"):
                            cells = [
                                cell.get_text(" ", strip=True)
                                for cell in row.find_all("td")
                            ]

                            if len(cells) != 3:
                                continue

                            if (
                                "英镑" not in cells[0]
                                and "GBP" not in cells[0]
                            ):
                                continue

                            buy = float(
                                cells[1].replace(",", "")
                            ) / 100

                            sell = float(
                                cells[2].replace(",", "")
                            ) / 100

                            if not 0 < buy <= sell:
                                raise ValueError(
                                    "交通银行报价异常"
                                )

                            collected_at = datetime.now(
                                ZoneInfo("Asia/Shanghai")
                            ).strftime("%Y-%m-%d %H:%M:%S")

                            return {
                                "银行": "交通银行",
                                "现汇买入价": round(buy, 5),
                                "现汇卖出价": round(sell, 5),
                                "现钞买入价": None,
                                "现钞卖出价": None,
                                "报价时间": None,
                                "采集时间": collected_at,
                                "数据来源": URL,
                                "状态": "采集成功"
                            }

                page.wait_for_timeout(1000)

            raise RuntimeError(
                "未找到交通银行英镑现汇报价"
            )

        finally:
            browser.close()


if __name__ == "__main__":
    print(collect_bocom())
