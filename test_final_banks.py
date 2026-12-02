
import json
import re

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright


BANKS = {
    "spdb": {
        "name": "浦发银行",
        "url": "https://www.spdb.com.cn/wh_pj/index.shtml"
    },
    "ceb": {
        "name": "光大银行",
        "url": "https://www.cebbank.com/site/ygzx/whpj/index.html"
    },
    "cmbc": {
        "name": "民生银行",
        "url": "https://www.cmbc.com.cn/cmbc/index/whym/index.html"
    }
}


OUTPUT = Path("bank_debug/final_banks")
OUTPUT.mkdir(parents=True, exist_ok=True)


GBP_PATTERN = re.compile(
    r"GBP|英镑|British Pound|Pound Sterling",
    re.I
)

DATE_PATTERN = re.compile(
    r"\d{4}[-年/.]\d{1,2}[-月/.]\d{1,2}"
    r"(?:日)?(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?"
)

TIME_PATTERN = re.compile(
    r"\b\d{1,2}:\d{2}:\d{2}\b"
)


def now_china():

    return datetime.now(
        ZoneInfo("Asia/Shanghai")
    ).strftime("%Y-%m-%d %H:%M:%S")


def test_bank(browser, code, info):

    result = {
        "银行": info["name"],
        "请求网址": info["url"],
        "实际网址": None,
        "HTTP状态": None,
        "网页标题": None,
        "采集时间": now_china(),
        "表格": [],
        "英镑候选数据": [],
        "候选接口": [],
        "日期候选": [],
        "时间候选": [],
        "异常": [],
        "状态": "待测试"
    }

    context = browser.new_context(
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
        viewport={
            "width": 1440,
            "height": 1000
        }
    )

    page = context.new_page()

    def record_response(response):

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
                for word in [
                    "json",
                    "text",
                    "xml",
                    "javascript"
                ]
            ):
                return

            body = response.text()

            if not GBP_PATTERN.search(body):
                return

            index = len(
                result["候选接口"]
            ) + 1

            matches = []

            for match in list(
                GBP_PATTERN.finditer(body)
            )[:8]:

                start = max(
                    0, match.start() - 120
                )

                end = min(
                    len(body), match.end() + 350
                )

                matches.append(
                    body[start:end]
                )

            result["候选接口"].append({
                "网址": response.url.split("?")[0],
                "请求方式": response.request.method,
                "英镑相关响应片段": matches
            })

            print(
                "发现英镑数据接口：",
                response.url.split("?")[0]
            )

        except Exception:

            pass

    page.on(
        "response",
        record_response
    )

    try:

        print("\n" + "=" * 55)
        print("正在测试：", info["name"])
        print("=" * 55)
        print("访问：", info["url"])

        response = page.goto(
            info["url"],
            wait_until="domcontentloaded",
            timeout=30000
        )

        result["HTTP状态"] = (
            response.status
            if response
            else None
        )

        result["实际网址"] = page.url
        result["网页标题"] = page.title()

        print(
            "HTTP状态：",
            result["HTTP状态"]
        )

        if result["HTTP状态"] in [
            401, 403, 412, 429
        ]:

            result["状态"] = "网站限制访问"

            print("网站限制访问，停止测试")

            return result

        page.wait_for_timeout(10000)

        for frame_index, frame in enumerate(
            page.frames
        ):

            try:

                body = frame.locator(
                    "body"
                ).inner_text(
                    timeout=5000
                )

                (
                    OUTPUT /
                    f"{code}_frame_{frame_index}.txt"
                ).write_text(
                    body,
                    encoding="utf-8"
                )

                result["日期候选"].extend(
                    DATE_PATTERN.findall(body)[:20]
                )

                result["时间候选"].extend(
                    TIME_PATTERN.findall(body)[:20]
                )

                lines = body.splitlines()

                for i, line in enumerate(lines):

                    if GBP_PATTERN.search(line):

                        nearby = "\n".join(
                            lines[
                                max(0, i - 4):
                                min(len(lines), i + 5)
                            ]
                        )

                        result[
                            "英镑候选数据"
                        ].append({
                            "类型": "网页文本",
                            "内容": nearby
                        })

                tables = frame.locator(
                    "table"
                ).all()

                for table in tables:

                    headers = table.locator(
                        "th"
                    ).all_inner_texts()

                    gbp_rows = []

                    for row in table.locator(
                        "tr"
                    ).all():

                        row_text = row.inner_text(
                            timeout=3000
                        ).strip()

                        if not GBP_PATTERN.search(
                            row_text
                        ):
                            continue

                        if len(row_text) > 800:
                            continue

                        cells = row.locator(
                            "td"
                        ).all_inner_texts()

                        if not cells:
                            continue

                        row_info = {
                            "文本": row_text,
                            "字段": cells
                        }

                        gbp_rows.append(row_info)

                        print(
                            "英镑报价候选行：",
                            row_text.replace(
                                "\n", " "
                            )
                        )

                    if gbp_rows:

                        if not headers:

                            headers = table.locator(
                                "tr"
                            ).first.locator(
                                "td"
                            ).all_inner_texts()

                        result["表格"].append({
                            "表头": headers,
                            "英镑数据行": gbp_rows
                        })

                        print("表头：", headers)

            except Exception as e:

                result["异常"].append(
                    f"Frame {frame_index}: {e}"
                )

        page.screenshot(
            path=str(
                OUTPUT / f"{code}.png"
            ),
            full_page=True
        )

        (
            OUTPUT / f"{code}.html"
        ).write_text(
            page.content(),
            encoding="utf-8"
        )

        result["日期候选"] = list(
            dict.fromkeys(
                result["日期候选"]
            )
        )

        result["时间候选"] = list(
            dict.fromkeys(
                result["时间候选"]
            )
        )

        result["英镑候选数据"] = (
            result["英镑候选数据"][:15]
        )

        if result["表格"]:

            result["状态"] = (
                "发现英镑报价表格，待验证"
            )

        elif result["候选接口"]:

            result["状态"] = (
                "发现英镑数据接口，待验证"
            )

        elif result["英镑候选数据"]:

            result["状态"] = (
                "发现英镑相关文本，待验证"
            )

        else:

            result["状态"] = (
                "暂未发现报价"
            )

    except Exception as e:

        result["异常"].append(str(e))
        result["状态"] = "测试失败"

        print("测试异常：", e)

    finally:

        context.close()

    print()

    print(
        info["name"],
        "：",
        result["状态"]
    )

    return result


def main():

    reports = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        try:

            for code, info in BANKS.items():

                report = test_bank(
                    browser,
                    code,
                    info
                )

                reports.append(report)

                (
                    OUTPUT / "report.json"
                ).write_text(
                    json.dumps(
                        reports,
                        ensure_ascii=False,
                        indent=2
                    ),
                    encoding="utf-8"
                )

        finally:

            browser.close()

    print("\n========== 最终测试结果 ==========")

    for report in reports:

        print("\n银行：", report["银行"])
        print("状态：", report["状态"])

        print(
            "报价表格：",
            len(report["表格"])
        )

        print(
            "候选接口：",
            len(report["候选接口"])
        )

        print(
            "日期候选：",
            report["日期候选"]
        )

    print(
        "\n完整报告：",
        OUTPUT / "report.json"
    )


if __name__ == "__main__":

    main()
