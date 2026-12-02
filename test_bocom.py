
from playwright.sync_api import sync_playwright
from pathlib import Path

URL = "https://www.bankcomm.com/"

OUTPUT = Path("bank_debug")
OUTPUT.mkdir(exist_ok=True)

KEYWORDS = [
    "外汇",
    "牌价",
    "结售汇",
    "汇率",
    "外币",
    "Forex",
    "Exchange"
]


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False
        )

        try:
            page = browser.new_page()

            page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=30000
            )

            page.wait_for_timeout(5000)

            print("\n===== 网页信息 =====")
            print("网页标题:", page.title())
            print("实际网址:", page.url)

            print("\n===== 相关链接 =====")

            for frame in page.frames:
                print("框架:", frame.url)

                links = frame.locator("a")

                for link in links.all():
                    try:
                        text = link.inner_text(
                            timeout=1000
                        ).strip()

                        href = link.get_attribute(
                            "href",
                            timeout=1000
                        ) or ""

                        combined = text + " " + href

                        if any(
                            k.lower() in combined.lower()
                            for k in KEYWORDS
                        ):
                            print(text, href)

                    except Exception:
                        continue

            print("\n===== 英镑数据行 =====")

            for frame in page.frames:
                rows = frame.locator("tr")

                for row in rows.all():
                    try:
                        text = row.inner_text(
                            timeout=1000
                        )

                        if "英镑" in text or "GBP" in text:
                            print(text)

                    except Exception:
                        continue

            (OUTPUT / "bocom.html").write_text(
                page.content(),
                encoding="utf-8"
            )

            page.screenshot(
                path=str(OUTPUT / "bocom.png"),
                full_page=True
            )

            print("\n网页截图和源码已保存")
            print("交通银行测试结束")

        finally:
            browser.close()


if __name__ == "__main__":
    main()
