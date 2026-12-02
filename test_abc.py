
from playwright.sync_api import sync_playwright
from pathlib import Path

URL = "https://ewealth.abchina.com/ForeignExchange/ListPrice/"

OUTPUT = Path("bank_debug")
OUTPUT.mkdir(exist_ok=True)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True
        )

        page = browser.new_page(
            viewport={"width": 1440, "height": 1000}
        )

        try:
            print("正在访问农业银行外汇牌价...")
            print("目标网址：", URL)

            response = page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=30000
            )

            print("实际网址：", page.url)
            print("网页标题：", page.title())

            if response:
                print("HTTP状态：", response.status)

            page.wait_for_timeout(5000)

            print("\n===== 网页内嵌框架 =====")

            for i, frame in enumerate(page.frames):
                print("框架地址：", frame.url)

                try:
                    body = frame.locator("body").inner_text(
                        timeout=5000
                    )

                    print("\n===== 网页正文 =====")
                    print(body[:12000])

                    print("\n===== 英镑数据行 =====")

                    found = False

                    for line in body.splitlines():
                        if (
                            "英镑" in line
                            or "GBP" in line.upper()
                        ):
                            print(line)
                            found = True

                    if not found:
                        print("当前框架未找到英镑")

                    print("\n===== 表格结构 =====")

                    tables = frame.locator("table")

                    for j in range(tables.count()):
                        print(f"\n表格 {j + 1}：")

                        table = tables.nth(j)

                        rows = table.locator("tr")

                        for k in range(min(rows.count(), 40)):
                            cells = rows.nth(k).locator(
                                "th, td"
                            ).all_inner_texts()

                            print(cells)

                    html_file = OUTPUT / f"abc_frame_{i}.html"

                    html_file.write_text(
                        frame.content(),
                        encoding="utf-8"
                    )

                except Exception as e:
                    print("框架读取失败：", str(e))

            page.screenshot(
                path=str(OUTPUT / "abc_rates.png"),
                full_page=True
            )

            (OUTPUT / "abc_rates.html").write_text(
                page.content(),
                encoding="utf-8"
            )

            print("\n网页截图和源码已保存")

        except Exception as e:
            print("农业银行采集失败：", str(e))

        finally:
            browser.close()

    print("\n农业银行测试结束")


if __name__ == "__main__":
    main()
