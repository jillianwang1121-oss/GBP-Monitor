
import streamlit as st

from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from digital_bank_panel import (
    render_digital_banks
)

from digital_rate_cache import (
    load_cache,
    write_cache
)


CHINA_TZ = ZoneInfo("Asia/Shanghai")

TEST_CACHE_PATH = (
    Path(__file__).parent
    / "cache"
    / "test_digital_rates.json"
)


st.set_page_config(
    page_title="Revolut缓存容错测试",
    page_icon="🛡️",
    layout="wide"
)

st.title("GBP Monitor V2.4")

st.warning(
    "当前为模拟故障测试环境，"
    "不访问Revolut官网，"
    "不使用正式报价缓存。"
)


with st.sidebar:

    st.header("测试控制台")

    mode = st.radio(
        "模拟采集场景",
        [
            "全部采集成功",
            "跨境汇款采集失败",
            "货币兑换采集失败",
            "全部采集失败",
            "返回异常汇率"
        ]
    )

    amount = st.number_input(
        "换汇本金 GBP",
        min_value=1.0,
        value=10000.0
    )

    direction = st.radio(
        "换汇方向",
        [
            "GBP → CNY",
            "CNY → GBP"
        ]
    )

    if st.button(
        "模拟网页重新启动"
    ):

        for key in [
            "digital_rates",
            "digital_errors",
            "digital_updated",
            "digital_recovered"
        ]:

            st.session_state.pop(
                key,
                None
            )

        st.rerun()

    if st.button(
        "模拟缓存超过24小时"
    ):

        cache = load_cache(
            TEST_CACHE_PATH
        )

        old_time = (
            datetime.now(CHINA_TZ)
            - timedelta(hours=25)
        ).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        for rate in cache.values():

            rate["采集时间"] = old_time

        write_cache(
            cache,
            TEST_CACHE_PATH
        )

        st.session_state.pop(
            "digital_rates",
            None
        )

        st.rerun()

    if st.button(
        "清空测试缓存"
    ):

        if TEST_CACHE_PATH.exists():

            TEST_CACHE_PATH.unlink()

        for key in [
            "digital_rates",
            "digital_errors",
            "digital_updated",
            "digital_recovered"
        ]:

            st.session_state.pop(
                key,
                None
            )

        st.rerun()


# ============================
# 模拟采集器
# ============================

def mock_collector():

    now = datetime.now(
        CHINA_TZ
    ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    fx = {
        "平台": "Revolut",
        "报价类型": "货币兑换",
        "兑换方向": "GBP → CNY",
        "参考汇率": 8.6432,
        "页面示例费用GBP": 10.0,
        "报价时间": None,
        "采集时间": now,
        "状态": "模拟参考报价"
    }

    transfer = {
        "平台": "Revolut",
        "报价类型": "跨境汇款",
        "兑换方向": "GBP → CNY",
        "参考汇率": 8.64322,
        "页面示例费用GBP": None,
        "报价时间": None,
        "采集时间": now,
        "状态": "模拟参考报价"
    }

    if mode == "全部采集成功":

        return [fx, transfer], []

    if mode == "跨境汇款采集失败":

        return [fx], [{
            "平台": "Revolut",
            "错误": "模拟跨境汇款网络超时"
        }]

    if mode == "货币兑换采集失败":

        return [transfer], [{
            "平台": "Revolut",
            "错误": "模拟货币兑换网络超时"
        }]

    if mode == "返回异常汇率":

        fx["参考汇率"] = 999

        return [fx, transfer], []

    return [], [{
        "平台": "Revolut",
        "错误": "模拟官网访问失败"
    }]


render_digital_banks(
    amount=amount,
    is_sell=(
        direction == "GBP → CNY"
    ),
    collector=mock_collector,
    cache_path=TEST_CACHE_PATH
)
