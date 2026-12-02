from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urljoin

BANKS = {
    "abc": ("农业银行", "https://www.abchina.com/"),
    "bocom": ("交通银行", "https://www.bankcomm.com/"),
    "psbc": ("邮储银行", "https://www.psbc.com/")
}

KEYWORDS = [
    "外汇牌价",
    "外汇行情",
    "结售汇",
    "外汇汇率",
    "外汇报价",
    "实时汇率",
    "外汇"
]

OUTPUT = Path(__file__).parent / "bank_debug"
OUTPUT.mkdir(exist_ok=True)


def test_bank(browser, code, bank, url):
    print("\n" + "=" * 60)
    print("正在检查：", bank)
    print("官网：", url)

    page = browser.new_page()

    try:
        response = page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=25000
        )

        page.wait_for_timeout(3000)

        print("实际网址：", page.url)

        if response:
            print("HTTP状态：", response.status)

        print("网页标题：", page.title())

        links = page.locator("a").evaluate_all(
            """elements => elements.map(a => ({
                text: a.innerText.trim(),
                href: a.getAttribute('href')
            }))"""
        )

        found = set()

        for link in links:
            text = link.get("text", "")
            href = link.get("href") or ""

            if any(k in text for k in KEYWORDS):
                full_url = urljoin(page.url, href)
                item = (text, full_url)

                if item not in found:
                    found.add(item)
                    print("发现相关入口：", text)
                    print(full_url)

        html = page.content()

        (OUTPUT / f"{code}.html").write_text(
            html,
            encoding="utf-8"
        )

        page.screenshot(
            path=str(OUTPUT / f"{code}.png"),
            full_page=True
        )

        print("相关入口数量：", len(found))
        print("网页源码和截图已保存")

    except Exception as e:
        print("访问失败：", str(e))

    finally:
        page.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True
        )

        try:
            for code, (bank, url) in BANKS.items():
                test_bank(browser, code, bank, url)

        finally:
            browser.close()

    print("\n全部银行测试结束")


if __name__ == "__main__":
    main()