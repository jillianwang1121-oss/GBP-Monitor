
import streamlit as st

from streamlit_option_menu import option_menu

from ui_theme import render_brand

from comparison_service import (
    STRICT_MODE,
    REFERENCE_MODE
)


# =====================================
# 页面导航配置
# =====================================

PAGES = [
    "市场概览",
    "银行比价",
    "换汇计算",
    "历史趋势",
    "数据监控",
    "数字金融",
    "汇率提醒"
]

PAGE_ICONS = [
    "grid-1x2",
    "arrow-left-right",
    "calculator",
    "graph-up",
    "shield-check",
    "wallet2",
    "bell"
]

PAGE_INFO = {
    "市场概览": {
        "subtitle": "Market Overview",
        "description": "多银行汇率监控与跨境换汇决策工作台"
    },
    "银行比价": {
        "subtitle": "Compare Rates",
        "description": "比较银行现汇报价，寻找符合条件的换汇方案"
    },
    "换汇计算": {
        "subtitle": "Cost Calculator",
        "description": "综合手续费、有效汇率与净到账金额分析"
    },
    "历史趋势": {
        "subtitle": "Historical Trends",
        "description": "分析历史汇率记录及市场变化趋势"
    },
    "数据监控": {
        "subtitle": "Data Intelligence",
        "description": "监控数据时效、采集质量及系统稳定性"
    },
    "数字金融": {
        "subtitle": "Digital Banking",
        "description": "Revolut与Monzo跨境金融参考信息"
    },
    "汇率提醒": {
        "subtitle": "Rate Alerts",
        "description": "根据严格比价候选报价判断目标汇率"
    }
}


# =====================================
# 统一侧边栏
# =====================================

def render_sidebar():

    with st.sidebar:

        render_brand()

        st.caption("WORKSPACE")

        selected_page = option_menu(
            menu_title=None,
            options=PAGES,
            icons=PAGE_ICONS,
            default_index=0,
            orientation="vertical",
            key="main_navigation",
            styles={
                "container": {
                    "padding": "0!important",
                    "background-color": "#FFFFFF"
                },
                "icon": {
                    "font-size": "15px"
                },
                "nav-link": {
                    "font-size": "14px",
                    "font-weight": "500",
                    "text-align": "left",
                    "margin": "3px 0",
                    "padding": "12px 14px",
                    "border-radius": "9px",
                    "color": "#475569",
                    "--hover-color": "#F1F5F9"
                },
                "nav-link-selected": {
                    "background-color": "#E7F2EE",
                    "color": "#087F5B",
                    "font-weight": "600"
                }
            }
        )

        st.divider()

        st.caption("EXCHANGE SETTINGS")

        direction = st.selectbox(
            "换汇方向",
            [
                "英镑结汇 GBP → CNY",
                "人民币购汇 CNY → GBP"
            ],
            key="global_direction"
        )

        amount = st.number_input(
            "换汇本金 GBP",
            min_value=1.0,
            value=10000.0,
            step=100.0,
            format="%.2f",
            key="global_amount"
        )

        comparison_mode = st.selectbox(
            "比价模式",
            [
                REFERENCE_MODE,
                STRICT_MODE
            ],
            key="global_comparison_mode"
        )

        if comparison_mode == STRICT_MODE:

            st.caption(
                "仅使用通过严格质量检查的近期报价。"
            )

        else:

            st.caption(
                "允许部分时效未知或延迟的参考报价。"
            )

        st.divider()

        st.caption("DATA SETTINGS")

        auto_refresh = st.toggle(
            "自动刷新银行报价",
            value=True,
            key="global_auto_refresh"
        )

        refresh_requested = st.button(
            "刷新银行报价",
            type="primary",
            width="stretch",
            key="global_refresh"
        )

        st.caption(
            "银行工作台自动刷新间隔：60秒"
            if auto_refresh
            else "当前为手动刷新模式"
        )

        st.divider()

        st.caption("INSTITUTION COVERAGE")

        col1, col2 = st.columns(2)

        col1.metric("银行", "12")
        col2.metric("数字平台", "2")

        st.caption(
            "Revolut手动查询 · Monzo官方入口"
        )

        st.divider()

        st.caption(
            "GBP Monitor · V2.5"
        )

        st.caption(
            "FX Intelligence & Cost Decisions"
        )

    is_sell = direction.startswith("英镑")

    return {
        "page": selected_page,
        "direction": direction,
        "is_sell": is_sell,
        "amount": amount,
        "comparison_mode": comparison_mode,
        "auto_refresh": auto_refresh,
        "refresh_requested": refresh_requested,
        "rate_col": (
            "现汇买入价"
            if is_sell
            else "现汇卖出价"
        )
    }
