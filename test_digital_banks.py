
import json
import re

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright


SOURCES = {
    "monzo": {
        "name": "Monzo",
        "url": "https://monzo.com/currency-converter"
    },
    "revolut_fx": {
        "name": "Revolut 汇率转换器",
        "url": (
            "https://www.revolut.com/en-GB/"
            "currency-converter/"
            "convert-gbp-to-cny-exchange-rate/"
        )
    },
    "revolut_transfer": {
        "name": "Revolut 中国汇款",
        "url": (
            "https://www.revolut.com/en-GB/"
            "money-transfer/send-money-to-china/"
        )
    }
}


OUTPUT = Path("bank_debug/digital_banks")
OUTPUT.mkdir(parents=True, exist_ok=True)


def now_china():

    return datetime.now(
        ZoneInfo("Asia/Shanghai")
    ).strftime("%Y-%m-%d %H:%M:%S")


def safe_url(url):

    parts = urlsplit(url)

    return (
        parts.scheme + "://" +
        parts.netloc + parts.path
    )


def test_source(browser, code, info):

    result = {
        "平台": info["name"],
        "请求网址": info["url"],
        "实际网址": None,
        "HTTP状态": None,
        "采集时间": now_china(),
        "网页标题": None,
        "候选接口": [],
        "汇率相关文本": [],
        "人民币选项": [],
        "按钮": [],
        "下拉选项": [],
        "异常": []
    }

    context = browser.new_context(
        locale="en-GB",
        timezone_id="Europe/London",
        viewport={
            "width": 1440,
            "height": 1000
        }
    )

    page = context.new_page()

    def on_response(response):

        try:

            if response.request.resource_type not in [
                "xhr", "fetch"
            ]:
                return

            if response.status != 200:
                return

            content_type = response.headers.get(
                "content-type", ""
            ).lower()

            if not any(
                word in content_type
                for word in ["json", "text"]
            ):
                return

            body = response.text()

            if not re.search(
                r"\bCNY\b|\bCNH\b",
                body,
                re.I
            ):
                return

            snippets = []

            for match in list(
                re.finditer(
                    r"\bCNY\b|\bCNH\b",
                    body,
                    re.I
                )
            )[:8]:

                snippets.append(
                    body[
                        max(0, match.start() - 150):
                        min(len(body), match.end() + 350)
                    ]
                )

            result["候选接口"].append({
                "网址": safe_url(response.url),
                "请求方式": response.request.method,
                "人民币相关数据": snippets
            })

            print(
                "发现人民币相关接口：",
                safe_url(response.url)
            )

        except Exception:

            pass

    page.on("response", on_response)

    try:

        print("\n" + "=" * 55)
        print("正在测试：", info["name"])
        print("=" * 55)

        response = page.goto(
            info["url"],
            wait_until="domcontentloaded",
            timeout=30000
        )

        result["HTTP状态"] = (
            response.status if response else None
        )

        result["实际网址"] = safe_url(page.url)
        result["网页标题"] = page.title()

        print("HTTP状态：", result["HTTP状态"])

        if result["HTTP状态"] in [
            401, 403, 412, 429
        ]:

            result["异常"].append(
                "网站限制访问，停止测试"
            )

            return result

        page.wait_for_timeout(8000)

        if code == "monzo":

            selects = page.locator("select").all()

            for select in selects:

                options = select.locator(
                    "option"
                ).all()

                for option in options:

                    text = option.inner_text().strip()

                    value = option.get_attribute(
                        "value"
                    )

                    if re.search(
                        r"CNY|Chinese Yuan|Renminbi",
                        text,
                        re.I
                    ) or value == "CNY":

                        result["人民币选项"].append({
                            "文本": text,
                            "值": value
                        })

                    result["下拉选项"].append(text)

            if len(selects) >= 2:

                try:

                    first_options = selects[0].locator(
                        "option"
                    ).all_text_contents()

                    second_options = selects[1].locator(
                        "option"
                    ).all_text_contents()

                    if any(
                        "GBP" in text
                        for text in first_options
                    ) and any(
                        "CNY" in text
                        for text in second_options
                    ):

                        selects[0].select_option(
                            value="GBP"
                        )

                        selects[1].select_option(
                            value="CNY"
                        )

                        page.wait_for_timeout(5000)

                        print("已尝试选择 GBP → CNY")

                except Exception as e:

                    result["异常"].append(
                        "货币选择：" + str(e)
                    )

        body = page.locator("body").inner_text(
            timeout=10000
        )

        lines = body.splitlines()

        pattern = re.compile(
            r"CNY|CNH|Chinese Yuan|Renminbi|"
            r"current rate|mid-market|"
            r"recipient gets|transfer fee|"
            r"additional fees|"
            r"you send|converted to|"
            r"£1\s*=|1\s*GBP\s*=|¥",
            re.I
        )

        for i, line in enumerate(lines):

            if pattern.search(line):

                nearby = "\n".join(
                    lines[
                        max(0, i - 2):
                        min(len(lines), i + 3)
                    ]
                )

                result["汇率相关文本"].append(
                    nearby
                )

        result["汇率相关文本"] = list(
            dict.fromkeys(
                result["汇率相关文本"]
            )
        )[:40]

        for button in page.locator(
            "button, [role='combobox']"
        ).all()[:50]:

            try:

                text = button.inner_text().strip()

                label = button.get_attribute(
                    "aria-label"
                )

                if text or label:

                    result["按钮"].append({
                        "文本": text[:120],
                        "标签": label
                    })

            except Exception:

                continue

        page.screenshot(
            path=str(OUTPUT / f"{code}.png"),
            full_page=False
        )

        (OUTPUT / f"{code}.txt").write_text(
            body,
            encoding="utf-8"
        )

        (OUTPUT / f"{code}.html").write_text(
            page.content(),
            encoding="utf-8"
        )

    except Exception as e:

        result["异常"].append(str(e))

    finally:

        context.close()

    return result


def main():

    reports = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        try:

            for code, info in SOURCES.items():

                report = test_source(
                    browser,
                    code,
                    info
                )

                reports.append(report)

                (OUTPUT / "report.json").write_text(
                    json.dumps(
                        reports,
                        ensure_ascii=False,
                        indent=2
                    ),
                    encoding="utf-8"
                )

        finally:

            browser.close()

    print("\n========== 测试结果 ==========")

    for report in reports:

        print("\n平台：", report["平台"])

        print(
            "HTTP状态：",
            report["HTTP状态"]
        )

        print(
            "候选接口：",
            len(report["候选接口"])
        )

        print(
            "汇率相关文本：",
            len(report["汇率相关文本"])
        )

    print(
        "\n完整报告：",
        OUTPUT / "report.json"
    )


if __name__ == "__main__":

    main()
