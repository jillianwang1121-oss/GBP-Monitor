
import streamlit as st
import pandas as pd
import plotly.express as px

from ui_theme import (
    apply_theme,
    render_page_header,
    render_footer,
    COLORS
)

from ui_navigation import (
    render_sidebar,
    PAGE_INFO
)


st.set_page_config(
    page_title="GBP Monitor | 汇英通",
    page_icon="💷",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_theme()


# =====================================
# 读取公共设置
# =====================================

settings = render_sidebar()

page = settings["page"]
amount = settings["amount"]
is_sell = settings["is_sell"]

comparison_mode = settings[
    "comparison_mode"
]

auto_refresh = settings[
    "auto_refresh"
]

page_info = PAGE_INFO[page]


# =====================================
# 统一页面标题
# =====================================

render_page_header(
    title=page,
    subtitle=page_info["subtitle"],
    description=page_info["description"]
)

st.caption(
    "DESIGN PREVIEW · 当前为导航交互测试"
)


# =====================================
# 模拟银行数据
# =====================================

banks = pd.DataFrame({
    "银行": [
        "建设银行",
        "中国银行",
        "农业银行",
        "招商银行",
        "交通银行"
    ],
    "现汇买入价": [
        8.69150,
        8.68750,
        8.68690,
        8.68403,
        8.68290
    ],
    "现汇卖出价": [
        8.75250,
        8.75200,
        8.74790,
        8.75379,
        8.74900
    ]
})

rate_col = settings["rate_col"]

banks = banks.sort_values(
    rate_col,
    ascending=not is_sell
)

best_rate = float(
    banks.iloc[0][rate_col]
)

best_bank = banks.iloc[0]["银行"]


# =====================================
# 模拟刷新
# =====================================

if settings["refresh_requested"]:

    st.toast(
        "刷新按钮交互正常",
        icon="✅"
    )


# =====================================
# 市场概览
# =====================================

if page == "市场概览":

    a, b, c, d = st.columns(4)

    a.metric(
        "最优模拟报价",
        f"{best_rate:.5f}"
    )

    b.metric(
        "预计兑换金额"
        if is_sell
        else "预计支付人民币",
        f"¥{amount * best_rate:,.2f}"
    )

    c.metric(
        "覆盖金融机构",
        "14"
    )

    d.metric(
        "模拟采集成功率",
        "100%"
    )

    st.subheader("汇率走势")

    trend = pd.DataFrame({
        "日期": [
            "11-23",
            "11-24",
            "11-25",
            "11-26",
            "11-27",
            "11-28"
        ],
        "参考汇率": [
            8.6500,
            8.6710,
            8.6630,
            8.6820,
            8.6750,
            8.6915
        ]
    })

    fig = px.line(
        trend,
        x="日期",
        y="参考汇率",
        markers=True,
        color_discrete_sequence=[
            COLORS["accent"]
        ]
    )

    fig.update_traces(
        line_width=2.8,
        marker_size=6
    )

    fig.update_layout(
        template="plotly_white",
        height=340,
        margin=dict(
            l=25,
            r=25,
            t=20,
            b=20
        ),
        xaxis_title=None,
        yaxis_title=None
    )

    fig.update_yaxes(
        tickformat=".4f",
        rangemode="normal",
        gridcolor="#E2E8F0"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.subheader("银行参考报价")

    st.dataframe(
        banks,
        hide_index=True,
        width="stretch"
    )


# =====================================
# 银行比价
# =====================================

elif page == "银行比价":

    a, b, c = st.columns(3)

    a.metric(
        "最优模拟报价银行",
        best_bank
    )

    b.metric(
        "参考汇率",
        f"{best_rate:.5f}"
    )

    c.metric(
        "换汇金额",
        f"£{amount:,.2f}"
    )

    ranking = banks.copy()

    ranking["预计人民币金额"] = (
        ranking[rate_col] * amount
    )

    st.dataframe(
        ranking,
        hide_index=True,
        width="stretch"
    )


# =====================================
# 换汇计算
# =====================================

elif page == "换汇计算":

    a, b = st.columns(2)

    a.metric(
        "换汇本金",
        f"£{amount:,.2f}"
    )

    b.metric(
        "模拟参考汇率",
        f"{best_rate:.5f}"
    )

    st.info(
        "后续将接入V2.4真实换汇成本计算引擎。"
    )


# =====================================
# 历史趋势
# =====================================

elif page == "历史趋势":

    st.metric(
        "已验证历史记录",
        "1,063"
    )

    st.caption(
        "以上为V2.4回归测试时的记录数量。"
    )

    st.info(
        "后续将接入SQLite历史数据库。"
    )


# =====================================
# 数据监控
# =====================================

elif page == "数据监控":

    a, b, c = st.columns(3)

    a.metric(
        "模拟采集成功率",
        "100%"
    )

    b.metric(
        "模拟报价覆盖率",
        "100%"
    )

    c.metric(
        "模拟缓存恢复",
        "0"
    )

    st.info(
        "后续将接入真实数据质量监控中心。"
    )


# =====================================
# 数字金融
# =====================================

elif page == "数字金融":

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader("Revolut")

            st.metric(
                "模拟参考汇率",
                "8.64320"
            )

            st.caption(
                "货币兑换及跨境汇款"
            )

    with right:

        with st.container(border=True):

            st.subheader("Monzo")

            st.caption(
                "英国数字银行"
            )

            st.link_button(
                "官方汇率转换器",
                "https://monzo.com/currency-converter"
            )


# =====================================
# 汇率提醒
# =====================================

elif page == "汇率提醒":

    target = st.number_input(
        "目标汇率",
        min_value=0.00001,
        value=8.8,
        step=0.01,
        format="%.5f"
    )

    st.metric(
        "目标汇率",
        f"{target:.5f}"
    )

    st.info(
        "当前仅测试输入组件，"
        "尚未连接真实汇率提醒引擎。"
    )


# =====================================
# 公共设置调试
# =====================================

with st.expander(
    "查看公共设置联动测试"
):

    st.json(settings)


render_footer()
