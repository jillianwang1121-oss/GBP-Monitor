
from playwright.sync_api import sync_playwright
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from bs4 import BeautifulSoup
import json

BANKS = {
    "icbc": ("工商银行", "https://www.icbc.com.cn/column/1438058341489590354.html"),
    "citic": ("中信银行", "https://www.citicbank.com/global/introduce/waihui/gerengouhui/"),
    "spdb": ("浦发银行", "https://per.spdb.com.cn/bank_card_and_payment/personalForex/"),
    "cib": ("兴业银行", "https://www.cib.com.cn/cn/homepage/FinServ/Info/foreign.html"),
    "ceb": ("光大银行", "https://www.cebbank.com/"),
    "pingan": ("平安银行", "https://bank.pingan.com/geren/waihuipaijia.shtml"),
    "cmbc": ("民生银行", "https://www.cmbc.com.cn/cmbc_new/tykh/zjjy/jqrmbjsh/index.html"),
    "hsbc": ("汇丰银行", "https://www.services.cn-banking.hsbc.com.cn/PublicContent/common/rate/zh/exchange-rates.html")
}

OUTPUT = Path("bank_debug")
OUTPUT.mkdir(exist_ok=True)

KEYWORDS = [
    "外汇牌价",
    "外汇行情",
    "外汇汇率",
    "结售汇",
    "汇率查询",
    "外币牌价",
    "外汇",
    "Forex",
    "Exchange"
]


def test_bank(item):
    code, (bank, url) = item

    report = {
        "银行": bank,
        "官网": url,
        "状态": "待测试",
        "英镑报价": [],
        "相关入口": []
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True
            )

            try:
                page = browser.new_page()

                response = page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=25000
                )

                page.wait_for_timeout(5000)

                report["实际网址"] = page.url
                report["网页标题"] = page.title()
                report["HTTP状态"] = (
                    response.status if response else None
                )

                for i, frame in enumerate(page.frames):
                    try:
                        html = frame.content()

                        path = OUTPUT / (
                            f"{code}_frame_{i}.html"
                        )

                        path.write_text(
                            html,
                            encoding="utf-8"
                        )

                        soup = BeautifulSoup(
                            html,
                            "html.parser"
                        )

                        for row in soup.find_all("tr"):
                            text = row.get_text(
                                " | ", strip=True
                            )

                            if "英镑" in text or "GBP" in text:
                                table = row.find_parent("table")

                                headers = []

                                if table:
                                    headers = [
                                        r.get_text(
                                            " | ",
                                            strip=True
                                        )
                                        for r in table.find_all(
                                            "tr"
                                        )[:5]
                                    ]

                                report["英镑报价"].append({
                                    "数据行": text,
                                    "表格前五行": headers,
                                    "来源": frame.url
                                })

                        links = frame.locator("a")

                        for link in links.evaluate_all(
                            """elements => elements.map(e => ({
                                text: e.textContent.trim(),
                                url: e.href
                            }))"""
                        ):
                            combined = (
                                link["text"] + " " + link["url"]
                            )

                            if any(
                                k.lower() in combined.lower()
                                for k in KEYWORDS
                            ):
                                if link not in report["相关入口"]:
                                    report["相关入口"].append(link)

                    except Exception:
                        continue

                report["状态"] = (
                    "发现英镑报价"
                    if report["英镑报价"]
                    else "需要进一步检查"
                )

                try:
                    page.screenshot(
                        path=str(OUTPUT / f"{code}.png"),
                        full_page=True,
                        timeout=10000
                    )
                except Exception:
                    pass

            finally:
                browser.close()

    except Exception as e:
        report["状态"] = "访问失败"
        report["错误"] = str(e)

    return report


def main():
    print("开始批量测试八家银行...")

    with ThreadPoolExecutor(max_workers=3) as pool:
        reports = list(
            pool.map(test_bank, BANKS.items())
        )

    print("\n========== 批量测试结果 ==========")

    for report in reports:
        print("\n银行：", report["银行"])
        print("状态：", report["状态"])

        if "错误" in report:
            print("错误：", report["错误"])

        for quote in report["英镑报价"]:
            print("英镑报价：", quote["数据行"])
            print("表头：", quote["表格前五行"])

        print("相关入口：")

        for link in report["相关入口"][:10]:
            print(link["text"], link["url"])

        print("-" * 50)

    path = OUTPUT / "all_banks_report.json"

    path.write_text(
        json.dumps(
            reports,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n全部银行测试结束")
    print("完整报告：", path)


if __name__ == "__main__":
    main()
