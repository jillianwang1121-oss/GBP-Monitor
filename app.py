
import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import datetime
from zoneinfo import ZoneInfo

from rates_service import (
    get_live_rates,
    BANK_COUNT,
    TOTAL_INSTITUTIONS
)

from database import save_rates, get_record_count

from data_quality import evaluate_rate

from comparison_service import (
    STRICT_MODE,
    REFERENCE_MODE,
    can_compare,
    build_ranking,
    select_history_rates,
    select_alert_rates
)

from quality_panel import render_quality_panel
from cost_panel import render_cost_panel
from history_panel import render_history
from alert_panel import render_alert
from digital_bank_panel import render_digital_banks


CHINA_TZ = ZoneInfo("Asia/Shanghai")


# ============================
# 网页基础配置
# ============================

st.set_page_config(
    page_title="汇英通 GBP Monitor",
    page_icon="💷",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

[data-testid="stMetric"] {
    border: 1px solid #DCE3EA;
    padding: 18px;
    border-radius: 14px;
}

.stButton > button {
    border-radius: 10px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


st.title("💷 汇英通 GBP Monitor")

st.caption(
    "英镑兑人民币 · 全球多银行与数字金融比价平台 V2.4"
)


# ============================
# 侧边栏设置
# ============================

with st.sidebar:

    st.header("换汇设置")

    direction = st.radio(
        "换汇方向",
        [
            "英镑结汇 GBP → CNY",
            "人民币购汇 CNY → GBP"
        ]
    )

    amount = st.number_input(
        "计划兑换的英镑金额 GBP",
        min_value=1.0,
        value=10000.0,
        step=100.0
    )

    st.divider()

    comparison_mode = st.radio(
        "比价模式",
        [
            REFERENCE_MODE,
            STRICT_MODE
        ],
        index=0
    )

    if comparison_mode == REFERENCE_MODE:

        st.caption(
            "允许部分延迟及报价时效未知的数据"
            "参与参考比较。"
        )

    else:

        st.caption(
            "仅允许通过基础质量检查的近期报价"
            "参与比较。"
        )

    auto_refresh = st.toggle(
        "自动刷新",
        value=True
    )

    st.divider()

    st.subheader("平台覆盖范围")

    st.metric(
        "金融机构总数",
        TOTAL_INSTITUTIONS
    )

    st.caption(
        f"传统及国际银行：{BANK_COUNT} 家"
    )

    st.caption("数字金融机构：2 家")

    st.caption("独立采集测试通过：13 家")

    st.progress(13 / 14)

    st.caption(
        "12家银行自动采集"
    )

    st.caption(
        "Revolut手动采集"
    )

    st.caption(
        "Monzo官方查询入口"
    )

    st.divider()

    st.caption("报价单位：人民币 / 1英镑")

    st.caption("当前金额计算未扣除额外手续费")

    st.caption("数据来源：各机构公开报价")

    st.caption("版本：V2.4 · 质量与成本优化")


is_sell = direction.startswith("英镑")

rate_col = (
    "现汇买入价"
    if is_sell
    else "现汇卖出价"
)

result_label = (
    "预计到账人民币"
    if is_sell
    else "预计支付人民币"
)


# ============================
# 数据加载及历史记录
# ============================

@st.cache_data(
    ttl=60,
    show_spinner=False
)
def load_rates():

    rates, errors = get_live_rates()

    history_rates = select_history_rates(
        rates
    )

    database_error = None

    if history_rates:

        try:

            save_rates(history_rates)

        except Exception as error:

            database_error = str(error)

    return (
        rates,
        errors,
        datetime.now(CHINA_TZ),
        database_error
    )


# ============================
# 主网页
# ============================

@st.fragment(
    run_every=60 if auto_refresh else None
)
def dashboard():

    if st.button(
        "🔄 立即刷新汇率",
        key="refresh_main_rates"
    ):

        load_rates.clear()

    with st.spinner(
        "正在采集银行报价并检查数据质量..."
    ):

        rates, errors, updated, db_error = (
            load_rates()
        )

    if db_error:

        st.warning(
            f"历史数据库写入异常：{db_error}"
        )

    # 重新计算当前报价质量

    display_rates = []

    for raw_rate in rates:

        rate = dict(raw_rate)

        quality = evaluate_rate(rate)

        rate.update(quality)

        display_rates.append(rate)

    rates = display_rates

    live_rates = [
        rate
        for rate in rates
        if not rate.get("是否缓存", False)
        and rate["银行"] not in errors
    ]

    cached_rates = [
        rate
        for rate in rates
        if rate.get("是否缓存", False)
    ]

    comparable_rates = build_ranking(
        rates,
        is_sell=is_sell,
        mode=comparison_mode
    )

    strict_rates = select_alert_rates(rates)

    excluded_rates = [
        rate
        for rate in rates
        if not can_compare(
            rate,
            comparison_mode
        )
    ]

    st.caption(
        "最近数据加载完成时间："
        + updated.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        + "（北京时间）"
    )

    # ========================
    # 核心运行指标
    # ========================

    a, b, c, d, e = st.columns(5)

    a.metric(
        "配置银行",
        f"{BANK_COUNT} 家"
    )

    b.metric(
        "本次采集成功",
        f"{len(live_rates)} 家"
    )

    c.metric(
        "比价候选",
        f"{len(comparable_rates)} 家"
    )

    d.metric(
        "缓存恢复",
        f"{len(cached_rates)} 家"
    )

    e.metric(
        "采集失败",
        f"{len(errors)} 家"
    )

    st.caption(
        "缓存恢复不计入本次采集成功数量。"
        "采集失败数量包含已恢复缓存的银行。"
    )

    if errors:

        st.warning(
            f"本次有{len(errors)}家银行采集失败，"
            f"其中{len(cached_rates)}家已恢复缓存。"
        )

    st.divider()

    # ========================
    # 比价模式说明
    # ========================

    st.subheader("当前比价模式")

    if comparison_mode == STRICT_MODE:

        st.success(
            "严格比价模式：仅使用通过基础质量检查"
            "的近期报价。"
        )

    else:

        st.warning(
            "参考比价模式：可能包含延迟或时效未知的"
            "报价，排序结果不代表当前实际成交价格。"
        )

    st.caption(
        "两种模式均排除缓存报价、过期报价、"
        "异常数据及指定待核实数据源。"
    )

    # ========================
    # 市场概览
    # ========================

    st.subheader("市场概览")

    if comparable_rates:

        best = comparable_rates[0]

        worst = comparable_rates[-1]

        best_rate = float(
            best[rate_col]
        )

        worst_rate = float(
            worst[rate_col]
        )

        difference = (
            abs(best_rate - worst_rate)
            * amount
        )

        m1, m2, m3, m4 = st.columns(4)

        multiple_banks = (
            len(comparable_rates) >= 2
        )

        m1.metric(
            "样本最优报价银行"
            if multiple_banks
            else "唯一候选银行",
            best["银行"]
        )

        m2.metric(
            "最优样本参考汇率"
            if multiple_banks
            else "候选参考汇率",
            f"{best_rate:.5f}"
        )

        m3.metric(
            result_label,
            f"¥{amount * best_rate:,.2f}"
        )

        m4.metric(
            "样本最大换汇差额",
            f"¥{difference:,.2f}"
            if multiple_banks
            else "暂无"
        )

        st.caption(
            f"首位候选报价质量："
            f"{best['数据质量']}"
        )

        st.caption(
            "以上金额均未扣除额外手续费。"
        )

        if not multiple_banks:

            st.info(
                "当前只有一家银行符合条件，"
                "无法形成有效的多银行比较。"
            )

    else:

        st.warning(
            "当前模式下暂无符合条件的银行报价。"
        )

        if comparison_mode == STRICT_MODE:

            st.caption(
                "可以切换至参考比价模式查看其他报价。"
            )

    # ========================
    # 双模式排行榜
    # ========================

    st.divider()

    st.subheader("🏆 银行汇率排行榜")

    if comparable_rates:

        ranking_rows = []

        best_rate = float(
            comparable_rates[0][rate_col]
        )

        for index, rate in enumerate(
            comparable_rates,
            start=1
        ):

            fx = float(rate[rate_col])

            ranking_rows.append({
                "排名": index,
                "银行": rate["银行"],
                "参考汇率": fx,
                result_label: amount * fx,
                "与首位金额差": (
                    abs(best_rate - fx)
                    * amount
                ),
                "数据质量": rate["数据质量"],
                "报价时间": rate.get("报价时间"),
                "报价延迟分钟": rate.get(
                    "报价延迟分钟"
                )
            })

        ranking = pd.DataFrame(
            ranking_rows
        )

        st.dataframe(
            ranking,
            hide_index=True,
            width="stretch",
            column_config={
                "参考汇率":
                    st.column_config.NumberColumn(
                        format="%.5f"
                    ),
                result_label:
                    st.column_config.NumberColumn(
                        format="¥%.2f"
                    ),
                "与首位金额差":
                    st.column_config.NumberColumn(
                        format="¥%.2f"
                    ),
                "报价延迟分钟":
                    st.column_config.NumberColumn(
                        format="%.2f"
                    )
            }
        )

        # ====================
        # 银行报价对比图
        # ====================

        st.subheader("银行报价对比")

        fig = px.bar(
            ranking,
            x="银行",
            y=result_label,
            color="数据质量",
            text_auto=".2f",
            color_discrete_map={
                "基础检查通过": "#16A34A",
                "延迟报价": "#EAB308",
                "时效未知": "#94A3B8"
            }
        )

        fig.update_layout(
            height=380,
            xaxis_title=None,
            yaxis_title="人民币 CNY",
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20
            ),
            legend=dict(
                orientation="h",
                y=-0.2
            )
        )

        fig.update_yaxes(
            rangemode="tozero"
        )

        st.plotly_chart(
            fig,
            width="stretch",
            key="main_ranking_chart"
        )

    else:

        st.info(
            "暂无符合当前比价模式的报价。"
        )

    # ========================
    # 未参与排名的报价
    # ========================

    st.divider()

    st.subheader("其他参考及缓存报价")

    st.caption(
        "以下报价未满足当前模式的比价条件，"
        "仅用于信息查询，不构成交易推荐。"
    )

    if excluded_rates:

        excluded_df = pd.DataFrame(
            excluded_rates
        )

        excluded_columns = [
            "银行",
            "现汇买入价",
            "现汇卖出价",
            "数据质量",
            "报价时效",
            "报价时间",
            "采集时间",
            "是否缓存",
            "问题说明"
        ]

        st.dataframe(
            excluded_df.reindex(
                columns=excluded_columns
            ),
            hide_index=True,
            width="stretch",
            column_config={
                "现汇买入价":
                    st.column_config.NumberColumn(
                        format="%.5f"
                    ),
                "现汇卖出价":
                    st.column_config.NumberColumn(
                        format="%.5f"
                    )
            }
        )

    else:

        st.caption("暂无其他参考报价")

    # ========================
    # 完整银行报价明细
    # ========================

    with st.expander(
        "查看全部银行外汇牌价明细"
    ):

        if rates:

            all_df = pd.DataFrame(rates)

            all_df["参与当前比价"] = [
                can_compare(
                    rate,
                    comparison_mode
                )
                for rate in rates
            ]

            st.dataframe(
                all_df,
                hide_index=True,
                width="stretch"
            )

        else:

            st.info("暂无银行报价")

    # ========================
    # 数据质量监控中心
    # ========================


    render_quality_panel(
        rates,
        errors
    )

    # ========================
    # 换汇成本决策中心
    # ========================

    render_cost_panel(
        rates=rates,
        amount=amount,
        is_sell=is_sell,
        comparison_mode=comparison_mode
    )


    # ========================
    # 历史汇率走势
    # ========================

    st.divider()

    st.caption(
        "自V2.4起，新写入的历史记录"
        "仅使用通过严格比价规则的报价。"
        "此前版本的历史记录继续保留。"
    )

    try:

        st.caption(
            f"历史数据库记录数："
            f"{get_record_count()}"
        )

    except Exception as error:

        st.warning(
            f"无法读取历史记录数量：{error}"
        )

    render_history(is_sell)

    # ========================
    # 目标汇率提醒
    # ========================

    if strict_rates:

        render_alert(
            strict_rates,
            is_sell,
            amount
        )

    else:

        st.divider()

        st.subheader("🔔 目标汇率提醒")

        st.info(
            "当前没有符合严格质量规则的报价，"
            "暂不进行汇率提醒判断。"
        )

    # ========================
    # 数据及风险说明
    # ========================

    st.divider()

    with st.expander(
        "数据来源与使用说明"
    ):

        st.markdown("""
- 自动刷新开启时，网页每60秒尝试更新。
- 采集时间不等于银行报价发布时间。
- 报价质量规则为平台自定义规则。
- 严格比价通过不代表实际成交价格已核实。
- 缓存报价不参与排行榜、历史写入和提醒。
- 建设银行的具体交易类型仍待核实。
- 周末及节假日可能出现报价延迟。
- 实际汇率及手续费以金融机构为准。
        """)


dashboard()


# ============================
# 数字金融平台
# ============================

render_digital_banks(
    amount,
    is_sell
)


st.divider()

st.caption(
    "GBP Monitor V2.4 · "
    "Multi-bank FX Comparison & Data Quality Monitoring"
)
