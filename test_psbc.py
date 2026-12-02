from playwright.sync_api import sync_playwright
from pathlib import Path

URL = "https://www.psbc.com/cn/common/bjfw/whpjcx/"

OUTPUT = Path(__file__).parent / "bank_debug"
OUTPUT.mkdir(exist_ok=True)

with sync_playwright() as p:

    browser = p.chromium.launch(headless=True)

    try:
        page = browser.new_page()

        print("正在访问邮储银行外汇牌价...")

        response = page.goto(
            URL,
            wait_until="domcontentloaded",
            timeout=30000
        )

        page.wait_for_timeout(5000)

        print("网页标题：", page.title())
        print("实际网址：", page.url)

        if response:
            print("HTTP状态：", response.status)

        print("\n===== 网页正文 =====\n")

        body = page.locator("body").inner_text()
        print(body[:15000])

        print("\n===== 英镑数据行 =====\n")

        rows = page.locator("tr").all()

        found = False

        for row in rows:
            text = row.inner_text()

            if "英镑" in text or "GBP" in text:
                print(text)
                found = True

        if not found:
            print("主页面未找到英镑表格行")

        print("\n===== 网页内嵌框架 =====\n")

        for i, frame in enumerate(page.frames):

            print("框架地址：", frame.url)

            if frame == page.main_frame:
                continue

            try:
                text = frame.locator("body").inner_text(
                    timeout=5000
                )

                print(text[:10000])

                (OUTPUT / f"psbc_frame_{i}.html").write_text(
                    frame.content(),
                    encoding="utf-8"
                )

            except Exception as e:
                print("框架读取失败：", e)

        (OUTPUT / "psbc_rates.html").write_text(
            page.content(),
            encoding="utf-8"
        )

        page.screenshot(
            path=str(OUTPUT / "psbc_rates.png"),
            full_page=True
        )

        print("\n网页截图和源码已保存")

    except Exception as e:
        print("采集失败：", e)

    finally:
        browser.close()

print("\n邮储银行测试结束")