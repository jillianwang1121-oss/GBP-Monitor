
import re
import math

from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright


MONZO_URL = (
    "https://monzo.com/currency-converter"
)

REVOLUT_FX_URL = (
    "https://www.revolut.com/en-GB/"
    "currency-converter/"
    "convert-gbp-to-cny-exchange-rate/"
)

REVOLUT_TRANSFER_URL = (
    "https://www.revolut.com/en-GB/"
    "money-transfer/send-money-to-china/"
)

CHINA_TZ = ZoneInfo("Asia/Shanghai")


def now_china():

    return datetime.now(CHINA_TZ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def make_result(quote_type, rate, url, fee=None):

    rate = float(rate)

    if not math.isfinite(rate) or rate <= 0:

        raise ValueError("汇率数值异常")

    return {
        "平台": "Revolut",
        "报价类型": quote_type,
        "兑换方向": "GBP → CNY",
        "参考汇率": round(rate, 5),
        "页面示例费用GBP": fee,
        "报价时间": None,
        "采集时间": now_china(),
        "数据来源": url,
        "状态": "参考报价·实际交易以App为准"
    }


def open_page(browser, url):

    context = browser.new_context(
        locale="en-GB",
        timezone_id="Europe/London",
        viewport={
            "width": 1440,
            "height": 1000
        }
    )

    try:

        page = context.new_page()

        response = page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=30000
        )

        if response and response.status >= 400:

            raise RuntimeError(
                f"HTTP {response.status}"
            )

        page.wait_for_timeout(5000)

        for label in [
            "Reject all",
            "Reject non-essential cookies"
        ]:

            try:

                button = page.get_by_role(
                    "button",
                    name=label,
                    exact=True
                ).first

                if button.is_visible():

                    button.click(timeout=2000)

                    break

            except Exception:

                pass

        return context, page

    except Exception:

        context.close()
        raise


def collect_revolut_fx(browser):

    context, page = open_page(
        browser,
        REVOLUT_FX_URL
    )

    try:

        body = page.locator("body").inner_text(
            timeout=10000
        )

        pattern = re.compile(
            r"Our current rate\s*"
            r"£\s*1\s*=\s*"
            r"[¥￥]\s*([\d,.]+)",
            re.I
        )

        match = pattern.search(body)

        if not match:

            raise RuntimeError(
                "未找到Revolut转换器汇率"
            )

        rate = float(
            match.group(1).replace(",", "")
        )

        fee_match = re.search(
            r"Additional fees\s*"
            r"£\s*([\d,.]+)",
            body,
            re.I
        )

        fee = None

        if fee_match:

            fee = float(
                fee_match.group(1).replace(",", "")
            )

        return make_result(
            "货币转换器参考价",
            rate,
            REVOLUT_FX_URL,
            fee
        )

    finally:

        context.close()


def collect_revolut_transfer(browser):

    context, page = open_page(
        browser,
        REVOLUT_TRANSFER_URL
    )

    try:

        body = page.locator("body").inner_text(
            timeout=10000
        )

        pattern = re.compile(
            r"You send\s*GBP\s*"
            r"£\s*1\s*=\s*"
            r"[¥￥]\s*([\d,.]+)"
            r"\s*Recipient gets\s*CNY",
            re.I
        )

        match = pattern.search(body)

        if not match:

            raise RuntimeError(
                "未找到Revolut中国汇款汇率"
            )

        rate = float(
            match.group(1).replace(",", "")
        )

        return make_result(
            "英国至中国汇款参考价",
            rate,
            REVOLUT_TRANSFER_URL
        )

    finally:

        context.close()


def get_digital_rates():

    results = []
    errors = []

    collectors = [
        ("Revolut 换汇", collect_revolut_fx),
        ("Revolut 汇款", collect_revolut_transfer)
    ]

    try:

        with sync_playwright() as p:

            browser = p.chromium.launch(
                headless=False
            )

            try:

                for name, collector in collectors:

                    print("正在采集：", name)

                    try:

                        result = collector(browser)

                        results.append(result)

                        print(result)

                    except Exception as e:

                        errors.append({
                            "平台": name,
                            "错误": str(e)
                        })

                        print("采集失败：", e)

            finally:

                browser.close()

    except Exception as e:

        errors.append({
            "平台": "Revolut",
            "错误": str(e)
        })

    return results, errors


if __name__ == "__main__":

    rates, errors = get_digital_rates()

    print("\n========== 测试结果 ==========")

    print(f"成功采集：{len(rates)}/2")

    print(f"失败来源：{len(errors)}")

    for error in errors:
        print(error)
