
import streamlit as st
import pandas as pd
import plotly.express as px

from ui_theme import COLORS

from database import (
    get_history,
    get_record_count
)

from data_quality import evaluate_rate

from comparison_service import (
    build_ranking,
    select_alert_rates,
    STRICT_MODE
)

from rates_service import (
    BANK_COUNT,
    TOTAL_INSTITUTIONS
)


# =====================================
# 1. 计算市场概览指标
# =====================================

def build_market_summary(
    rates,
    errors,
    settings
):

    amount = settings["amount"]
    is_sell = settings["is_sell"]
    mode = settings["comparison_mode"]
    rate_col = settings["rate_col"]

    live_rates = [
        rate for rate in rates
        if not rate.get("是否缓存", False)
        and rate["银行"] not in errors
    ]

    cached_rates = [
        rate for rate in rates
        if rate.get("是否缓存", False)
    ]

    ranking = build_ranking(
        rates,
        is_sell=is_sell,
        mode=mode
    )

    strict_rates = select_alert_rates(rates)

    best = ranking[0] if ranking else None

    best_rate = (
        float(best[rate_col])
        if best else None
    )

    estimated_amount = (
        amount * best_rate
        if best_rate is not None
        else None
    )

    success_rate = (
        len(live_rates) / BANK_COUNT * 100
    )

    coverage_rate = (
        len(rates) / BANK_COUNT * 100
    )

    return {
        "live_count": len(live_rates),
        "cached_count": len(cached_rates),
        "success_rate": success_rate,
        "coverage_rate": coverage_rate,
        "strict_count": len(strict_rates),
        "ranking": ranking,
        "best": best,
        "best_rate": best_rate,
        "estimated_amount": estimated_amount
    }


# =====================================
# 2. 核心金融指标
# =====================================

def render_market_metrics(
    summary,
    settings
):

    best = summary["best"]
    best_rate = summary["best_rate"]
    estimated = summary["estimated_amount"]

    amount = settings["amount"]
    is_sell = settings["is_sell"]

    a, b, c, d = st.columns(4)

    with a:

        st.metric(
            "最优候选汇率",
            f"{best_rate:.5f}"
            if best_rate is not None
            else "暂无"
        )

        if best:

            st.caption(
                best["银行"]
                + " · "
                + best.get("报价时效", "未知")
            )

        else:

            st.caption("暂无符合条件的报价")

    with b:

        st.metric(
            "预计到账人民币"
            if is_sell
            else "预计支付人民币",
            f"¥{estimated:,.2f}"
            if estimated is not None
            else "暂无"
        )

        st.caption(
            f"本金 £{amount:,.2f} · 未计费用"
        )

    with c:

        st.metric(
            "银行采集成功率",
            f"{summary['success_rate']:.1f}%"
        )

        st.caption(
            f"{summary['live_count']} / "
            f"{BANK_COUNT} 家银行"
        )

    with d:

        st.metric(
            "严格比价候选",
            f"{summary['strict_count']} / "
            f"{BANK_COUNT}"
        )

        st.caption("通过严格数据质量筛选")


# =====================================
# 3. 市场摘要
# =====================================

def render_market_snapshot(
    summary,
    settings
):

    ranking = summary["ranking"]

    st.subheader("市场摘要")

    a, b, c, d = st.columns(4)

    a.metric(
        "覆盖金融机构",
        str(TOTAL_INSTITUTIONS)
    )

    b.metric(
        "报价覆盖率",
        f"{summary['coverage_rate']:.1f}%"
    )

    c.metric(
        "缓存恢复",
        str(summary["cached_count"])
    )

    d.metric(
        "当前比价候选",
        str(len(ranking))
    )

    if not ranking:

        st.warning(
            "当前模式下没有符合条件的银行报价。"
        )

        return

    if len(ranking) < 2:

        st.caption(
            "当前仅有一家银行符合比价条件，"
            "无法进行跨银行价差比较。"
        )

        return

    rate_col = settings["rate_col"]

    best_rate = float(
        ranking[0][rate_col]
    )

    worst_rate = float(
        ranking[-1][rate_col]
    )

    difference = abs(
        best_rate - worst_rate
    )

    amount_difference = (
        difference * settings["amount"]
    )

    st.markdown(
        f"当前候选银行的报价差距为 "
        f"**{difference:.5f} CNY/GBP**，"
        f"按照计划换汇金额计算，"
        f"人民币金额差异约为 "
        f"**¥{amount_difference:,.2f}**。"
    )

    st.caption(
        "以上仅比较报价差异，未计入手续费。"
    )


# =====================================
# 4. 真实历史汇率趋势
# =====================================

def render_market_history(settings):

    st.subheader("历史汇率走势")

    st.caption(
        "历史数据来自本地SQLite数据库，"
        "不代表统一市场中间价。"
    )

    try:

        record_count = get_record_count()

        st.caption(
            f"累计历史记录：{record_count:,} 条"
        )

        history = get_history(hours=24)

        df = pd.DataFrame(history)

    except Exception as error:

        st.warning(
            f"历史数据暂时无法读取：{error}"
        )

        return

    if df.empty:

        st.info("最近24小时暂无历史汇率记录。")

        return

    required_columns = {
        "bank",
        "collected_at",
        "buy_rate",
        "sell_rate"
    }

    if not required_columns.issubset(
        df.columns
    ):

        st.warning(
            "历史数据库返回字段与首页图表"
            "所需字段不一致。"
        )

        return

    history_rate_col = (
        "buy_rate"
        if settings["is_sell"]
        else "sell_rate"
    )

    df["collected_at"] = pd.to_datetime(
        df["collected_at"],
        errors="coerce"
    )

    df[history_rate_col] = pd.to_numeric(
        df[history_rate_col],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "bank",
            "collected_at",
            history_rate_col
        ]
    )

    df = df[
        df[history_rate_col] > 0
    ]

    if df.empty:

        st.info("暂无可用于绘图的有效历史数据。")

        return

    bank_names = sorted(
        df["bank"].unique().tolist()
    )

    default_bank = (
        "农业银行"
        if "农业银行" in bank_names
        else bank_names[0]
    )

    selected_bank = st.selectbox(
        "选择历史报价银行",
        bank_names,
        index=bank_names.index(default_bank),
        key="overview_history_bank"
    )

    bank_df = df[
        df["bank"] == selected_bank
    ].copy()

    bank_df = bank_df.sort_values(
        "collected_at"
    )

    rate_name = (
        "现汇买入价"
        if settings["is_sell"]
        else "现汇卖出价"
    )

    bank_df = bank_df.rename(
        columns={
            "collected_at": "采集时间",
            history_rate_col: rate_name
        }
    )

    latest = float(
        bank_df.iloc[-1][rate_name]
    )

    highest = float(
        bank_df[rate_name].max()
    )

    lowest = float(
        bank_df[rate_name].min()
    )

    a, b, c = st.columns(3)

    a.metric(
        "最新历史记录",
        f"{latest:.5f}"
    )

    b.metric(
        "24小时记录最高值",
        f"{highest:.5f}"
    )

    c.metric(
        "24小时记录最低值",
        f"{lowest:.5f}"
    )

    fig = px.line(
        bank_df,
        x="采集时间",
        y=rate_name,
        markers=True,
        color_discrete_sequence=[
            COLORS["accent"]
        ]
    )

    fig.update_traces(
        line=dict(width=2.5),
        marker=dict(size=4),
        hovertemplate=(
            "采集时间：%{x}<br>"
            "汇率：%{y:.5f}"
            "<extra></extra>"
        )
    )

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=340,
        margin=dict(
            l=25,
            r=25,
            t=20,
            b=25
        ),
        font=dict(
            color=COLORS["secondary"]
        ),
        xaxis_title="采集时间",
        yaxis_title="CNY / GBP",
        hovermode="x unified"
    )



    rate_range = highest - lowest

    padding = max(
        rate_range * 0.15,
        0.0005
    )

    fig.update_yaxes(
        range=[
            lowest - padding,
            highest + padding
        ],
        tickformat=".5f",
        gridcolor="#E2E8F0",
        zeroline=False
    )

    fig.update_xaxes(
        showgrid=False
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="overview_history_chart"
    )

    if highest == lowest:

        st.info(
            "当前银行在所选时间范围内的"
            "历史报价保持不变，"
            "暂未观察到汇率波动。"
        )


    if highest == lowest:

        st.info(
            "当前银行在所选时间范围内的"
            "历史报价保持不变，"
            "暂未观察到汇率波动。"
        )



    st.caption(
        f"{selected_bank} · "
        f"{len(bank_df)} 条历史记录。"
        "横轴为采集时间，纵轴为局部汇率范围。"
        "最高值和最低值仅代表已采集记录。"
    )


# =====================================
# 5. 银行报价速览
# =====================================

def render_market_quotes(
    summary,
    settings
):

    st.subheader("银行报价速览")

    ranking = summary["ranking"]

    if not ranking:

        st.info("当前暂无可比较的银行报价。")

        return

    rows = []

    rate_col = settings["rate_col"]

    for index, rate in enumerate(
        ranking[:6],
        start=1
    ):

        fx = float(rate[rate_col])

        quality = evaluate_rate(rate)

        rows.append({
            "排名": index,
            "银行": rate["银行"],
            "参考汇率": fx,
            "预计人民币金额": (
                fx * settings["amount"]
            ),
            "报价时效": quality["报价时效"],
            "报价时间": (
                rate.get("报价时间")
                or "未公开"
            )
        })

    df = pd.DataFrame(rows)

    st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        column_config={
            "参考汇率":
                st.column_config.NumberColumn(
                    format="%.5f"
                ),
            "预计人民币金额":
                st.column_config.NumberColumn(
                    format="¥%.2f"
                )
        }
    )

    st.caption(
        "仅展示当前比价模式下排名靠前的银行。"
        "所有金额均未计入实际手续费。"
    )


# =====================================
# 6. 数据健康状态
# =====================================

def render_market_health(
    rates,
    errors
):

    st.subheader("数据健康状态")

    counts = {}

    for rate in rates:

        quality = evaluate_rate(rate)

        name = quality["数据质量"]

        counts[name] = (
            counts.get(name, 0) + 1
        )

    missing = max(
        0,
        BANK_COUNT - len(rates)
    )

    if missing:

        counts["未获得报价"] = missing

    if not counts:

        st.info("暂无数据质量信息。")

        return

    quality_colors = {
        "基础检查通过": "#087F5B",
        "延迟报价": "#D4A72C",
        "时效未知": "#94A3B8",
        "待核实参考报价": "#D97706",
        "过期报价": "#DC2626",
        "缓存报价": "#6366F1",
        "无效数据": "#991B1B",
        "异常价差": "#EA580C",
        "时间异常": "#BE123C",
        "未获得报价": "#64748B"
    }

    for name, count in counts.items():

        col1, col2 = st.columns([4, 1])

        col1.write(name)

        col2.write(
            f"{count} 家"
        )

        percent = min(
            1.0,
            count / BANK_COUNT
        )

        color = quality_colors.get(
            name,
            "#94A3B8"
        )

        st.markdown(
            '<div style="'
            'height:7px;'
            'background:#E2E8F0;'
            'border-radius:8px;">'
            f'<div style="'
            f'width:{percent * 100:.2f}%;'
            f'background:{color};'
            'height:7px;'
            'border-radius:8px;">'
            '</div></div>',
            unsafe_allow_html=True
        )

    if errors:

        st.warning(
            f"本轮有 {len(errors)} 家银行"
            "采集失败，部分报价可能来自缓存。"
        )

        with st.expander("查看采集异常"):

            for bank, error in errors.items():

                st.write(
                    f"{bank}：{error}"
                )

    else:

        st.caption(
            "本轮银行数据采集未报告异常。"
        )

    st.caption(
        "采集成功不等于报价实时，"
        "请同时关注报价时效及交易口径。"
    )


# =====================================
# 7. 市场概览统一入口
# =====================================

def render_market_overview(
    rates,
    errors,
    settings,
    updated=None
):

    rates = [
        dict(rate)
        for rate in rates
    ]

    for rate in rates:

        rate.update(
            evaluate_rate(rate)
        )

    if updated is not None:

        st.caption(
            "最近银行查询时间："
            + updated.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            + "（北京时间）"
        )

    st.caption(
        "当前模式："
        + settings["comparison_mode"]
    )

    if settings["comparison_mode"] == STRICT_MODE:

        st.caption(
            "严格模式仅展示符合严格质量规则的报价。"
        )

    else:

        st.caption(
            "参考模式可能包含延迟或时效未知报价，"
            "不代表实际可成交价格。"
        )

    summary = build_market_summary(
        rates,
        errors,
        settings
    )

    render_market_metrics(
        summary,
        settings
    )

    st.divider()

    with st.container(border=True):

        render_market_history(
            settings
        )

    st.divider()

    left, right = st.columns(
        [1.7, 1]
    )

    with left:

        with st.container(border=True):

            render_market_quotes(
                summary,
                settings
            )

    with right:

        with st.container(border=True):

            render_market_health(
                rates,
                errors
            )

    st.divider()

    render_market_snapshot(
        summary,
        settings
    )
