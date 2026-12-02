
import streamlit as st

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from cost_panel import render_cost_panel

from comparison_service import (
    REFERENCE_MODE,
    STRICT_MODE
)


st.set_page_config(
    page_title="换汇成本面板测试",
    page_icon="💰",
    layout="wide"
)

st.title("GBP Monitor V2.4")

st.warning(
    "独立功能测试环境："
    "以下银行名称、报价及费用均为模拟测试数据。"
)


now = datetime.now(
    ZoneInfo("Asia/Shanghai")
)

fresh = now.strftime(
    "%Y-%m-%d %H:%M:%S"
)

delayed = (
    now - timedelta(hours=2)
).strftime(
    "%Y-%m-%d %H:%M:%S"
)


def make_rate(
    bank,
    buy,
    sell,
    quote_time,
    cached=False
):

    return {
        "银行": bank,
        "现汇买入价": buy,
        "现汇卖出价": sell,
        "报价时间": quote_time,
        "采集时间": fresh,
        "状态": (
            "缓存报价·本次采集失败"
            if cached
            else "采集成功"
        ),
        "是否缓存": cached
    }


rates = [
    make_rate(
        "模拟银行A",
        8.69,
        8.75,
        fresh
    ),
    make_rate(
        "模拟银行B",
        8.67,
        8.74,
        fresh
    ),
    make_rate(
        "模拟银行C",
        8.70,
        8.76,
        delayed
    ),
    make_rate(
        "模拟银行D",
        8.71,
        8.77,
        None
    ),
    make_rate(
        "模拟缓存银行",
        8.80,
        8.85,
        fresh,
        cached=True
    )
]


with st.sidebar:

    amount = st.number_input(
        "测试换汇本金 GBP",
        min_value=1.0,
        value=10000.0,
        step=100.0
    )

    direction = st.radio(
        "换汇方向",
        [
            "GBP → CNY",
            "CNY → GBP"
        ]
    )

    mode = st.radio(
        "比价模式",
        [
            REFERENCE_MODE,
            STRICT_MODE
        ]
    )


render_cost_panel(
    rates=rates,
    amount=amount,
    is_sell=(
        direction == "GBP → CNY"
    ),
    comparison_mode=mode
)
