from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo


def parse_rate(html, bank):
    soup = BeautifulSoup(html, "html.parser")

    if bank == "招商银行":
        for row in soup.select("table tbody tr"):
            cells = [
                td.get_text(strip=True)
                for td in row.select("td")
            ]

            if len(cells) >= 8 and cells[0] == "英镑":
                unit = float(cells[1])

                return {
                    "银行": bank,
                    "现汇买入价": round(float(cells[5]) / unit, 5),
                    "现钞买入价": round(float(cells[6]) / unit, 5),
                    "现汇卖出价": round(float(cells[3]) / unit, 5),
                    "现钞卖出价": round(float(cells[4]) / unit, 5),
                    "报价时间": cells[7],
                }

    elif bank == "建设银行":
        for row in soup.select("ul"):
            cells = [
                li.get_text(strip=True)
                for li in row.find_all("li", recursive=False)
            ]

            if len(cells) >= 4 and cells[0] == "英镑":
                return {
                    "银行": bank,
                    "现汇买入价": float(cells[1]),
                    "现钞买入价": None,
                    "现汇卖出价": float(cells[2]),
                    "现钞卖出价": None,
                    "报价时间": cells[3],
                }

    raise ValueError(f"{bank}：未找到英镑报价")


def collect_browser_rate(bank, url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if bank == "招商银行":
                page.locator(
                    "table tbody tr"
                ).filter(has_text="英镑").first.wait_for(
                    timeout=20000
                )

            elif bank == "建设银行":
                page.locator(
                    "li"
                ).filter(has_text="英镑").first.wait_for(
                    timeout=20000
                )

            rate = parse_rate(page.content(), bank)

            rate["采集时间"] = datetime.now(
                ZoneInfo("Asia/Shanghai")
            ).strftime("%Y-%m-%d %H:%M:%S")

            rate["数据来源"] = url
            rate["状态"] = "采集成功"

            return rate

        finally:
            browser.close()


if __name__ == "__main__":
    files = {
        "招商银行": "cmb_rendered.html",
        "建设银行": "ccb_rendered.html",
    }

    for bank, filename in files.items():
        try:
            with open(filename, encoding="utf-8") as f:
                rate = parse_rate(f.read(), bank)

            print(bank, "解析成功")
            print(rate)

        except Exception as e:
            print(bank, "解析失败:", e)