import requests
import re
from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo

BEIJING = ZoneInfo("Asia/Shanghai")

SOURCES = {
    "中国银行": "https://www.boc.cn/sourcedb/whpj/",
    "招商银行": "https://fx.cmbchina.com/hq/",
    "建设银行": "https://www2.ccb.cn/chn/forex/exchange-quotations.shtml"
}


def fetch_page(url):
    response = requests.get(
        url,
        headers={"User-Agent": "GBP-Monitor prototype"},
        timeout=12
    )
    response.raise_for_status()

    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding

    return BeautifulSoup(response.text, "html.parser")


def now():
    return datetime.now(BEIJING).strftime("%Y-%m-%d %H:%M:%S")


def find_row(soup):
    for row in soup.find_all("tr"):
        cells = [
            cell.get_text(" ", strip=True)
            for cell in row.find_all("td")
        ]
        if cells and cells[0] in ("英镑", "GBP"):
            return cells

    raise ValueError("未找到英镑数据行")


def make_rate(bank, buy, sell, cash_buy, cash_sell, quote_time):
    buy = float(buy)
    sell = float(sell)

    if not 1 < buy <= sell < 30:
        raise ValueError("报价方向或单位异常")

    return {
        "银行": bank,
        "现汇买入价": buy,
        "现汇卖出价": sell,
        "现钞买入价": cash_buy,
        "现钞卖出价": cash_sell,
        "报价时间": quote_time,
        "采集时间": now(),
        "数据来源": SOURCES[bank],
        "状态": "采集成功"
    }


def get_boc():
    soup = fetch_page(SOURCES["中国银行"])
    c = find_row(soup)

    quote_time = c[6]

    if len(c) > 7 and c[7] not in quote_time:
        quote_time += " " + c[7]

    return make_rate(
        "中国银行",
        float(c[1]) / 100,
        float(c[3]) / 100,
        float(c[2]) / 100 if c[2] else None,
        float(c[4]) / 100 if c[4] else None,
        quote_time
    )


def get_cmb():
    soup = fetch_page(SOURCES["招商银行"])
    c = find_row(soup)

    unit = float(c[1])

    page_text = soup.get_text(" ", strip=True)
    match = re.search(
        r"当前日期\s*[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)",
        page_text
    )

    date = match.group(1) if match else "日期未提供"

    return make_rate(
        "招商银行",
        float(c[5]) / unit,
        float(c[3]) / unit,
        float(c[6]) / unit if c[6] else None,
        float(c[4]) / unit if c[4] else None,
        date + " " + c[7]
    )


def get_ccb():
    soup = fetch_page(SOURCES["建设银行"])
    c = find_row(soup)

    return make_rate(
        "建设银行",
        c[1],
        c[2],
        None,
        None,
        c[3]
    )


def get_all_rates():
    results = []
    errors = {}

    collectors = {
        "中国银行": get_boc,
        "招商银行": get_cmb,
        "建设银行": get_ccb
    }

    for bank, collector in collectors.items():
        try:
            results.append(collector())
        except Exception as e:
            errors[bank] = str(e)

    return results, errors


if __name__ == "__main__":
    rates, errors = get_all_rates()

    for rate in rates:
        print(rate)

    for bank, error in errors.items():
        print(bank, "采集失败:", error)
