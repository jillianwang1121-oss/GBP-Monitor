
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo
import re
import time
import json


BANKS = {
    "icbc": (
        "工商银行",
        "https://www.icbc.com.cn/column/1438058341489590354.html"
    ),
    "pingan": (
        "平安银行",
        "https://bank.pingan.com/geren/waihuipaijia.shtml"
    ),
    "hsbc": (
        "汇丰银行",
        "https://www.services.cn-banking.hsbc.com.cn/PublicContent/common/rate/zh/exchange-rates.html"
    )
}


def now_china():
    return datetime.now(ZoneInfo("Asia/Shanghai"))


def number(value):
    return float(value.replace(",", "").strip())


def make_result(bank, url, buy, sell,
                quote_time=None,
                cash_buy=None,
                cash_sell=None,
                status="采集成功"):

    if not 0 < buy <= sell:
        raise ValueError("银行报价异常")

    return {
        "银行": bank,
        "现汇买入价": round(buy, 5),
        "现汇卖出价": round(sell, 5),
        "现钞买入价": cash_buy,
        "现钞卖出价": cash_sell,
        "报价时间": quote_time,
        "采集时间": now_china().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "数据来源": url,
        "状态": status
    }


def parse_date(text):
    match = re.search(
        r"(\d{4})[年/-](\d{1,2})[月/-](\d{1,2})日?",
        text
    )

    if not match:
        return None

    y, m, d = map(int, match.groups())

    clock = re.search(
        r"\d{2}:\d{2}:\d{2}", text
    )

    date = f"{y:04d}-{m:02d}-{d:02d}"

    if clock:
        return date + " " + clock.group()

    return date


def parse_bank(code, soup, url):

    bank = BANKS[code][0]

    for row in soup.find_all("tr"):

        cells = [
            c.get_text(" ", strip=True)
            for c in row.find_all(
                ["td", "th"], recursive=False
            )
        ]

        if not cells:
            continue

        currency = re.sub(
            r"\s+", "", cells[0]
        ).upper()

        if currency not in (
            "英镑", "英镑(GBP)", "GBP"
        ):
            continue

        try:

            # 工商银行
            if code == "icbc" and len(cells) in (4, 5):

                buy = number(cells[1]) / 100
                sell = number(cells[2]) / 100

                quote_time = parse_date(
                    " ".join(cells[3:])
                )

                return make_result(
                    bank, url, buy, sell,
                    quote_time=quote_time,
                    status="参考报价·交易类型待核实"
                )

            # 平安银行
            if code == "pingan" and len(cells) == 3:

                buy = number(cells[1]) / 100
                sell = number(cells[2]) / 100

                return make_result(
                    bank, url, buy, sell,
                    status="参考报价·单位及时效待核实"
                )

            # 汇丰银行
            if code == "hsbc" and len(cells) == 5:

                cash_sell = number(cells[1])
                sell = number(cells[2])
                buy = number(cells[3])
                cash_buy = number(cells[4])

                text = soup.get_text(
                    " ", strip=True
                )

                match = re.search(
                    r"最后更新时间\s*[:：]\s*"
                    r"(\d{4}年\d{1,2}月\d{1,2}日)",
                    text
                )

                quote_time = (
                    parse_date(match.group(1))
                    if match else None
                )

                status = "报价时效待核实"

                if quote_time:
                    quote_date = datetime.strptime(
                        quote_time, "%Y-%m-%d"
                    ).date()

                    age = (
                        now_china().date() - quote_date
                    ).days

                    if age > 0:
                        status = f"非当日报价·{age}天前"
                    elif age == 0:
                        status = "当日报价·无具体时间"

                return make_result(
                    bank, url, buy, sell,
                    quote_time=quote_time,
                    cash_buy=round(cash_buy, 5),
                    cash_sell=round(cash_sell, 5),
                    status=status
                )

        except (ValueError, IndexError):
            continue

    return None


def collect_bank(code):

    bank, url = BANKS[code]

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True
        )

        try:

            page = browser.new_page()

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            deadline = time.monotonic() + 20

            while time.monotonic() < deadline:

                for frame in page.frames:

                    try:
                        soup = BeautifulSoup(
                            frame.content(),
                            "html.parser"
                        )
                    except Exception:
                        continue

                    result = parse_bank(
                        code, soup, frame.url
                    )

                    if result:
                        return result

                page.wait_for_timeout(1000)

            raise RuntimeError(
                f"未找到{bank}有效英镑报价"
            )

        finally:
            browser.close()


def collect_icbc():
    return collect_bank("icbc")


def collect_pingan():
    return collect_bank("pingan")


def collect_hsbc():
    return collect_bank("hsbc")


if __name__ == "__main__":

    success = 0

    print("\n========== 新增银行测试 ==========\n")

    for code, (bank, url) in BANKS.items():

        print(f"正在采集：{bank}")

        try:

            result = collect_bank(code)

            print(json.dumps(
                result,
                ensure_ascii=False,
                indent=2
            ))

            success += 1

        except Exception as e:

            print(f"采集失败：{e}")

        print("-" * 45)

    print(f"\n成功采集：{success}/3 家银行")
