
import streamlit as st
import pandas as pd
import plotly.express as px

from ui_theme import (
    apply_theme,
    render_brand,
    render_page_header,
    render_footer,
    COLORS
)


st.set_page_config(
    page_title="GBP Monitor | 汇英通",
    page_icon="💷",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_theme()


# =====================================
# 侧边栏
# =====================================

with st.sidebar:

    render_brand()

    st.caption("WORKSPACE")

    st.radio(
        "功能导航",
        [
            "市场概览",
            "银行比价",
            "换汇计算",
            "历史趋势",
            "数据监控",
            "数字金融",
            "汇率提醒"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("EXCHANGE SETTINGS")

    st.radio(
        "换汇方向",
        [
            "GBP → CNY",
            "CNY → GBP"
        ]
    )

    amount = st.number_input(
        "换汇本金 GBP",
        min_value=1.0,
        value=10000.0,
        step=100.0
    )

    st.toggle(
        "自动刷新",
        value=True
    )

    st.divider()

    st.caption("GBP Monitor V2.5")


# =====================================
# 页面标题
# =====================================

render_page_header(
    title="市场概览",
    subtitle="Market Overview",
    description=(
        "多银行汇率监控与跨境换汇决策工作台"
    )
)

st.caption(
    "DESIGN PREVIEW · 当前为模拟数据视觉测试"
)


# =====================================
# 核心指标
# =====================================

a, b, c, d = st.columns(4)

a.metric(
    "最优参考汇率",
    "8.69150"
)

b.metric(
    "预计兑换金额 · 未扣费",
    f"¥{amount * 8.6915:,.2f}"
)

c.metric(
    "覆盖金融机构",
    "14"
)

d.metric(
    "数据采集成功率",
    "100%"
)


# =====================================
# 汇率图表
# =====================================

st.subheader("汇率走势")

df = pd.DataFrame({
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
    df,
    x="日期",
    y="参考汇率",
    markers=True,
    color_discrete_sequence=[
        COLORS["accent"]
    ]
)

fig.update_traces(
    line=dict(
        width=2.8,
        shape="linear"
    ),
    marker=dict(
        size=6
    ),
    hovertemplate=(
        "日期：%{x}<br>"
        "参考汇率：%{y:.5f}"
        "<extra></extra>"
    )
)


fig.update_layout(
    template="plotly_white",
    paper_bgcolor="#FFFFFF",
    plot_bgcolor="#FFFFFF",
    height=320,
    margin=dict(
        l=25,
        r=25,
        t=20,
        b=20
    ),
    font=dict(
        color=COLORS["secondary"]
    ),
    xaxis_title=None,
    yaxis_title=None
)

fig.update_yaxes(
    gridcolor="#E2E8F0",
    zeroline=False,
    tickformat=".4f",
    rangemode="normal",
    fixedrange=False
)

fig.update_xaxes(
    showgrid=False
)

st.plotly_chart(
    fig,
    width="stretch"
)


# =====================================
# 银行报价表格
# =====================================

st.subheader("银行参考报价")

bank_df = pd.DataFrame({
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
    ],
    "数据质量": [
        "延迟报价",
        "延迟报价",
        "基础检查通过",
        "时效未知",
        "时效未知"
    ]
})

st.dataframe(
    bank_df,
    hide_index=True,
    width="stretch",
    column_config={
        "现汇买入价": st.column_config.NumberColumn(
            format="%.5f"
        ),
        "现汇卖出价": st.column_config.NumberColumn(
            format="%.5f"
        )
    }
)


# =====================================
# 组件视觉测试
# =====================================

st.subheader("组件样式测试")

left, right = st.columns(2)

with left:

    with st.container(border=True):

        st.markdown("**换汇计算**")

        st.number_input(
            "固定手续费 GBP",
            min_value=0.0,
            value=10.0
        )

        if st.button(
            "计算净到账金额",
            type="primary"
        ):

            st.success(
                "按钮交互测试成功"
            )

with right:

    with st.container(border=True):

        st.markdown("**数据状态**")

        st.success("基础检查通过")

        st.warning("历史缓存参考报价")

        st.error("数据采集异常")

        st.info("报价发布时间未知")


render_footer()
