
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

OUTPUT = Path("bank_debug/remaining")
OUTPUT.mkdir(parents=True, exist_ok=True)

BANKS = {
    "citic": (
        "中信银行",
        [
            "https://www.citicbank.com/global/introduce/waihui/qianzhengjiaofei/"
        ]
    ),
    "spdb": (
        "浦发银行",
        [
            "https://per.spdb.com.cn/bank_card_and_payment/personalForex/201605/t20160511_1126277.shtml",
            "https://per.spdb.com.cn/"
        ]
    ),
    "cib": (
        "兴业银行",
        [
            "https://personalbank.cib.com.cn/pers/main/pubinfo/ifxQuotationQuery.do"
        ]
    ),
    "ceb": (
        "光大银行",
        [
            "https://www.cebbank.com/"
        ]
    ),
    "cmbc": (
        "民生银行",
        [
            "https://www.cmbc.com.cn/",
            "https://www.cmbc.com.cn/cmbc_new/gskh/jrsc/whjqyw/jqjsh/index.html"
        ]
    )
}

GBP_PATTERN = re.compile(
    r"英镑|GBP|British Pound|Pound Sterling",
    re.I
)

RATE_PATTERN = re.compile(
    r"汇率|牌价|结售汇|结汇|购汇|"
    r"exchange.?rate|forex|quotation|fxrate",
    re.I
)


def inspect_bank(browser, code, name, urls):

    print("\n" + "=" * 50)
    print(f"正在测试：{name}")
    print("=" * 50)

    result = {
        "银行": name,
        "页面": [],
        "英镑候选数据": [],
        "候选接口": [],
        "相关入口": [],
        "异常": []
    }

    context = browser.new_context(
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
        viewport={"width": 1440, "height": 1000}
    )

    page = context.new_page()
    network = []

    def record_response(response):

        try:
            request = response.request

            if request.resource_type not in (
                "xhr", "fetch"
            ):
                return

            content_type = response.headers.get(
                "content-type", ""
            )

            if response.status != 200:
                return

            if not any(
                x in content_type.lower()
                for x in (
                    "json", "text", "xml", "javascript"
                )
            ):
                return

            body = response.text()

            if (
                GBP_PATTERN.search(body)
                or RATE_PATTERN.search(response.url)
                or RATE_PATTERN.search(body)
            ):

                item = {
                    "网址": response.url,
                    "请求方式": request.method,
                    "包含英镑": bool(
                        GBP_PATTERN.search(body)
                    ),
                    "内容预览": body[:1500]
                }

                network.append(item)

                file = OUTPUT / (
                    f"{code}_api_{len(network)}.txt"
                )

                file.write_text(
                    body,
                    encoding="utf-8"
                )

                print(
                    f"发现候选接口：{response.url}"
                )

        except Exception:
            pass

    page.on("response", record_response)

    for index, url in enumerate(urls):

        print(f"\n访问：{url}")

        try:

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            page.wait_for_timeout(8000)

            status = (
                response.status
                if response else None
            )

            result["页面"].append({
                "请求网址": url,
                "实际网址": page.url,
                "HTTP状态": status,
                "标题": page.title()
            })

            print(f"HTTP状态：{status}")
            print(f"实际网址：{page.url}")

            if status in (401, 403, 412, 429):
                print("网站限制访问，停止测试该入口")
                continue

            for frame_index, frame in enumerate(
                page.frames
            ):

                try:

                    body = frame.locator(
                        "body"
                    ).inner_text(timeout=5000)

                    file = OUTPUT / (
                        f"{code}_{index}_"
                        f"frame_{frame_index}.txt"
                    )

                    file.write_text(
                        body,
                        encoding="utf-8"
                    )

                    lines = body.splitlines()

                    for i, line in enumerate(lines):

                        if GBP_PATTERN.search(line):

                            nearby = "\n".join(
                                lines[
                                    max(0, i - 4):
                                    i + 8
                                ]
                            )

                            result[
                                "英镑候选数据"
                            ].append({
                                "来源": frame.url,
                                "内容": nearby
                            })

                    rows = frame.locator("tr")

                    for row in rows.all()[:500]:

                        text = row.inner_text(
                            timeout=2000
                        )

                        if (
                            GBP_PATTERN.search(text)
                            and len(text) < 800
                        ):

                            result[
                                "英镑候选数据"
                            ].append({
                                "来源": frame.url,
                                "表格行": text
                            })

                            print(
                                f"英镑候选行：{text}"
                            )

                    links = frame.locator(
                        "a[href]"
                    ).evaluate_all("""
                        elements => elements.map(a => ({
                            text: a.innerText.trim(),
                            url: a.href
                        }))
                    """)

                    for link in links:

                        if RATE_PATTERN.search(
                            link["text"]
                        ):

                            if link not in result[
                                "相关入口"
                            ]:

                                result[
                                    "相关入口"
                                ].append(link)

                except Exception as e:

                    result["异常"].append(
                        str(e)
                    )

            page.screenshot(
                path=str(
                    OUTPUT / f"{code}_{index}.png"
                ),
                full_page=True,
                timeout=15000
            )

            (OUTPUT / f"{code}_{index}.html").write_text(
                page.content(),
                encoding="utf-8"
            )

        except Exception as e:

            print(f"访问异常：{e}")

            result["异常"].append(
                str(e)
            )

    result["候选接口"] = network

    result["英镑候选数据"] = (
        result["英镑候选数据"][:20]
    )

    result["相关入口"] = (
        result["相关入口"][:30]
    )

    if result["英镑候选数据"]:

        result["状态"] = "发现候选数据，待验证"

    elif network:

        result["状态"] = "发现候选接口，待验证"

    else:

        result["状态"] = "暂未发现报价"

    print(f"\n{name}：{result['状态']}")

    context.close()

    return result


def main():

    results = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        for code, (name, urls) in BANKS.items():

            result = inspect_bank(
                browser,
                code,
                name,
                urls
            )

            results.append(result)

            (OUTPUT / "report.json").write_text(
                json.dumps(
                    results,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

        browser.close()

    print("\n========== 测试结果 ==========")

    for result in results:

        print(
            f"{result['银行']}："
            f"{result['状态']}"
        )

        print(
            f"候选数据："
            f"{len(result['英镑候选数据'])} 条"
        )

        print(
            f"候选接口："
            f"{len(result['候选接口'])} 个"
        )

    print(
        "\n完整报告："
        "bank_debug/remaining/report.json"
    )


if __name__ == "__main__":
    main()
