
import streamlit as st
import pandas as pd
import plotly.express as px

from ui_theme import COLORS

from data_quality import evaluate_rate

from comparison_service import (
    build_ranking,
    can_compare,
    STRICT_MODE
)

from rates_service import (
    BANK_COUNT,
    BANK_COLLECTORS
)


# =====================================
# 1. 构建银行比价报告
# =====================================

def build_comparison_report(
    rates,
    settings
):

    amount = settings["amount"]
    is_sell = settings["is_sell"]
    mode = settings["comparison_mode"]
    rate_col = settings["rate_col"]

    ranking = build_ranking(
        rates,
        is_sell=is_sell,
        mode=mode
    )

    if not ranking:
        return pd.DataFrame()

    best_rate = float(
        ranking[0][rate_col]
    )

    rows = []

    for index, rate in enumerate(
        ranking,
        start=1
    ):

        fx = float(rate[rate_col])

        quality = evaluate_rate(rate)

        difference = (
            best_rate - fx
            if is_sell
            else fx - best_rate
        )

        difference = max(
            0,
            difference
        )

        rows.append({
            "排名": index,
            "银行": rate["银行"],
            "参考汇率": fx,
            "预计人民币金额": round(
                fx * amount, 2
            ),
            "与首位汇率差": round(
                difference, 5
            ),
            "与首位金额差": round(
                difference * amount, 2
            ),
            "现汇买入价": rate.get(
                "现汇买入价"
            ),
            "现汇卖出价": rate.get(
                "现汇卖出价"
            ),
            "买卖价差": quality[
                "买卖价差"
            ],
            "价差百分比": quality[
                "价差百分比"
            ],
            "报价时效": quality[
                "报价时效"
            ],
            "数据质量": quality[
                "数据质量"
            ],
            "报价时间": (
                rate.get("报价时间")
                or "未公开"
            ),
            "采集时间": (
                rate.get("采集时间")
                or "未知"
            ),
            "数据来源": rate.get(
                "数据来源"
            ),
            "问题说明": quality[
                "问题说明"
            ]
        })

    return pd.DataFrame(rows)


# =====================================
# 2. 核心比价指标
# =====================================

def render_comparison_metrics(
    report,
    settings
):

    a, b, c, d = st.columns(4)

    is_sell = settings["is_sell"]

    if report.empty:

        a.metric("最优候选汇率", "暂无")

        b.metric(
            "预计人民币金额",
            "暂无"
        )

        c.metric(
            "候选银行",
            f"0 / {BANK_COUNT}"
        )

        d.metric(
            "最大金额差异",
            "暂无"
        )

        return

    best = report.iloc[0]

    a.metric(
        "最优候选汇率",
        f"{best['参考汇率']:.5f}"
    )

    with a:
        st.caption(
            f"{best['银行']} · "
            f"{best['报价时效']}"
        )

    b.metric(
        "预计到账人民币"
        if is_sell
        else "预计支付人民币",
        f"¥{best['预计人民币金额']:,.2f}"
    )

    with b:
        st.caption(
            f"£{settings['amount']:,.2f}"
            " · 未计费用"
        )

    c.metric(
        "候选银行",
        f"{len(report)} / {BANK_COUNT}"
    )

    with c:
        st.caption("当前比价模式")

    maximum = report[
        "与首位金额差"
    ].max()

    d.metric(
        "最大金额差异",
        f"¥{maximum:,.2f}"
        if len(report) >= 2
        else "暂无"
    )

    with d:
        st.caption(
            "候选报价之间的差异"
        )


# =====================================
# 3. 前三名银行卡片
# =====================================

def render_top_banks(
    report,
    settings
):

    if report.empty:
        return

    st.subheader("领先候选银行")

    st.caption(
        "按照当前换汇方向及比价模式排序。"
        "排名仅依据银行报价，未计实际费用。"
    )

    top = report.head(3)

    columns = st.columns(
        len(top)
    )

    for column, (_, row) in zip(
        columns,
        top.iterrows()
    ):

        with column:

            with st.container(border=True):

                rank = int(row["排名"])

                st.caption(
                    f"RANK {rank:02d}"
                )

                st.subheader(
                    row["银行"]
                )

                st.metric(
                    "参考汇率 CNY/GBP",
                    f"{row['参考汇率']:.5f}"
                )

                st.metric(
                    "预计到账人民币"
                    if settings["is_sell"]
                    else "预计支付人民币",
                    f"¥{row['预计人民币金额']:,.2f}"
                )

                freshness = row[
                    "报价时效"
                ]

                if freshness == "近期报价":

                    st.success(
                        "近期报价"
                    )

                elif freshness == "延迟报价":

                    st.warning(
                        "延迟报价"
                    )

                else:

                    st.info(
                        "报价时效未知"
                    )

                if rank == 1:

                    st.caption(
                        "当前报价排序首位"
                    )

                else:

                    difference = row[
                        "与首位金额差"
                    ]

                    if settings["is_sell"]:

                        st.caption(
                            f"较首位少到账 "
                            f"¥{difference:,.2f}"
                        )

                    else:

                        st.caption(
                            f"较首位多支付 "
                            f"¥{difference:,.2f}"
                        )

                st.caption(
                    "报价时间："
                    + str(row["报价时间"])
                )

                source = row["数据来源"]

                if (
                    isinstance(source, str)
                    and source.startswith(
                        "https://"
                    )
                ):

                    st.link_button(
                        "查看官方报价",
                        source,
                        width="stretch"
                    )


# =====================================
# 4. 完整银行排行榜
# =====================================

def render_ranking_table(
    report,
    settings
):

    st.subheader("银行报价排行榜")

    if report.empty:

        st.info(
            "当前模式下暂无符合条件的银行。"
        )

        return

    display = report[[
        "排名",
        "银行",
        "参考汇率",
        "预计人民币金额",
        "与首位金额差",
        "报价时效",
        "报价时间"
    ]].copy()

    amount_label = (
        "预计到账人民币"
        if settings["is_sell"]
        else "预计支付人民币"
    )

    difference_label = (
        "较首位少到账"
        if settings["is_sell"]
        else "较首位多支付"
    )

    display = display.rename(
        columns={
            "预计人民币金额":
                amount_label,
            "与首位金额差":
                difference_label
        }
    )

    st.dataframe(
        display,
        hide_index=True,
        width="stretch",
        column_config={
            "参考汇率":
                st.column_config.NumberColumn(
                    format="%.5f"
                ),
            amount_label:
                st.column_config.NumberColumn(
                    format="¥%.2f"
                ),
            difference_label:
                st.column_config.NumberColumn(
                    format="¥%.2f"
                )
        }
    )

    st.caption(
        "报价排名不代表实际净到账排名。"
        "实际手续费请在换汇计算页面另行评估。"
    )

    csv_data = report.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "下载银行比价报告 CSV",
        data=csv_data,
        file_name="GBP_bank_comparison.csv",
        mime="text/csv",
        key="download_bank_comparison"
    )


# =====================================
# 5. 报价金额差距图
# =====================================

def render_difference_chart(
    report,
    settings
):

    st.subheader("换汇金额差距分析")

    if len(report) < 2:

        st.info(
            "至少需要两家候选银行，"
            "才能进行金额差距比较。"
        )

        return

    chart_data = report.copy()

    chart_data["差距标签"] = (
        chart_data["与首位金额差"]
        .map(lambda value: f"¥{value:,.2f}")
    )

    fig = px.bar(
        chart_data,
        x="与首位金额差",
        y="银行",
        orientation="h",
        text="差距标签",
        color_discrete_sequence=[
            COLORS["accent"]
        ]
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        marker=dict(
            cornerradius=5
        ),
        hovertemplate=(
            "%{y}<br>"
            "与首位金额差：¥%{x:,.2f}"
            "<extra></extra>"
        )
    )

    maximum = float(
        chart_data[
            "与首位金额差"
        ].max()
    )

    fig.update_layout(
        template="plotly_white",
        height=max(
            300,
            len(chart_data) * 45 + 80
        ),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(
            l=20,
            r=85,
            t=20,
            b=40
        ),
        font=dict(
            color=COLORS["secondary"]
        ),
        xaxis_title=(
            "较首位少到账人民币"
            if settings["is_sell"]
            else "较首位多支付人民币"
        ),
        yaxis_title=None,
        showlegend=False
    )

    fig.update_xaxes(
        range=[
            0,
            max(1, maximum * 1.25)
        ],
        tickprefix="¥",
        gridcolor="#E2E8F0"
    )

    fig.update_yaxes(
        autorange="reversed",
        showgrid=False
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="comparison_difference_chart"
    )

    st.caption(
        "数值越小，越接近当前排序首位。"
        "所有金额均未计实际交易费用。"
    )


# =====================================
# 6. 银行买卖价差分析
# =====================================

def render_spread_chart(report):

    st.subheader("银行买卖价差")

    if report.empty:

        st.info("暂无可分析的候选报价。")

        return

    chart_data = report.sort_values(
        "价差百分比"
    ).copy()

    fig = px.bar(
        chart_data,
        x="银行",
        y="价差百分比",
        text_auto=".4f",
        color_discrete_sequence=[
            "#64748B"
        ]
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "%{x}<br>"
            "买卖价差：%{y:.4f}%"
            "<extra></extra>"
        )
    )

    fig.update_layout(
        template="plotly_white",
        height=320,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(
            l=20,
            r=20,
            t=30,
            b=30
        ),
        xaxis_title=None,
        yaxis_title="买卖价差百分比",
        font=dict(
            color=COLORS["secondary"]
        )
    )

    fig.update_yaxes(
        ticksuffix="%",
        rangemode="tozero",
        gridcolor="#E2E8F0"
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="comparison_spread_chart"
    )

    st.caption(
        "价差百分比 = "
        "（卖出价－买入价）÷ 买卖中间值 × 100%。"
        "价差不等同于银行实际收取的手续费。"
    )


# =====================================
# 7. 未纳入比价的银行
# =====================================

def render_excluded_banks(
    rates,
    errors,
    settings
):

    st.subheader("未纳入比价的银行")

    mode = settings["comparison_mode"]

    rate_map = {
        rate["银行"]: rate
        for rate in rates
    }

    rows = []

    for bank in BANK_COLLECTORS:

        rate = rate_map.get(bank)

        if rate is None:

            rows.append({
                "银行": bank,
                "现汇买入价": None,
                "现汇卖出价": None,
                "数据质量": "采集失败",
                "报价时间": "未知",
                "未纳入原因": errors.get(
                    bank,
                    "未获得报价"
                ),
                "数据来源": None
            })

            continue

        if can_compare(rate, mode):

            continue

        quality = evaluate_rate(rate)

        reason = quality["问题说明"]

        if (
            reason == "未发现基础异常"
        ):

            reason = (
                "未满足当前模式的"
                "完整比价条件"
            )

        if bank in errors:

            reason += (
                "；本轮采集异常："
                + str(errors[bank])
            )

        rows.append({
            "银行": bank,
            "现汇买入价": rate.get(
                "现汇买入价"
            ),
            "现汇卖出价": rate.get(
                "现汇卖出价"
            ),
            "数据质量": quality[
                "数据质量"
            ],
            "报价时间": (
                rate.get("报价时间")
                or "未公开"
            ),
            "未纳入原因": reason,
            "数据来源": rate.get(
                "数据来源"
            )
        })

    if not rows:

        st.success(
            "当前所有银行均符合比价条件。"
        )

        return

    st.caption(
        f"共 {len(rows)} 家银行未纳入"
        "当前模式的报价排行榜。"
    )

    df = pd.DataFrame(rows)

    st.dataframe(
        df,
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
                ),
            "数据来源":
                st.column_config.LinkColumn(
                    "官方来源",
                    display_text="查看来源"
                )
        }
    )

    st.caption(
        "未纳入比价不代表银行不可使用，"
        "仅代表当前报价未满足系统的"
        "时效、质量或交易口径要求。"
    )


# =====================================
# 8. 银行报价详细信息
# =====================================

def render_bank_details(report):

    if report.empty:
        return

    st.subheader("银行报价详情")

    banks = report[
        "银行"
    ].tolist()

    selected_bank = st.selectbox(
        "选择银行",
        banks,
        key="comparison_detail_bank"
    )

    row = report[
        report["银行"] == selected_bank
    ].iloc[0]

    with st.container(border=True):

        a, b, c = st.columns(3)

        a.metric(
            "现汇买入价",
            f"{row['现汇买入价']:.5f}"
        )

        b.metric(
            "现汇卖出价",
            f"{row['现汇卖出价']:.5f}"
        )

        c.metric(
            "买卖价差",
            f"{row['买卖价差']:.5f}"
        )

        st.write(
            "数据质量："
            + str(row["数据质量"])
        )

        st.write(
            "报价时效："
            + str(row["报价时效"])
        )

        st.write(
            "报价时间："
            + str(row["报价时间"])
        )

        st.write(
            "采集时间："
            + str(row["采集时间"])
        )

        st.caption(
            "质量说明："
            + str(row["问题说明"])
        )

        source = row["数据来源"]

        if (
            isinstance(source, str)
            and source.startswith(
                "https://"
            )
        ):

            st.link_button(
                "访问银行官方报价页面",
                source
            )


# =====================================
# 9. 银行比价工作台统一入口
# =====================================

def render_bank_comparison(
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

    if (
        settings["comparison_mode"]
        == STRICT_MODE
    ):

        st.info(
            "严格比价模式仅展示符合"
            "严格数据质量规则的银行报价。"
        )

    else:

        st.info(
            "参考比价模式可能包含延迟"
            "或时效未知的银行报价。"
            "实际成交价格以银行为准。"
        )

    report = build_comparison_report(
        rates,
        settings
    )

    render_comparison_metrics(
        report,
        settings
    )

    if report.empty:

        st.warning(
            "当前没有符合比价条件的银行，"
            "系统不会使用缓存或过期报价"
            "填充排行榜。"
        )

    else:

        st.divider()

        render_top_banks(
            report,
            settings
        )

        st.divider()

        with st.container(border=True):

            render_ranking_table(
                report,
                settings
            )

        st.divider()

        left, right = st.columns(2)

        with left:

            with st.container(border=True):

                render_difference_chart(
                    report,
                    settings
                )

        with right:

            with st.container(border=True):

                render_spread_chart(
                    report
                )

        st.divider()

        render_bank_details(
            report
        )

    st.divider()

    with st.container(border=True):

        render_excluded_banks(
            rates,
            errors,
            settings
        )

    with st.expander("查看比价规则"):

        st.markdown(
            """
- GBP → CNY：现汇买入价从高到低排序。
- CNY → GBP：现汇卖出价从低到高排序。
- 两种方向均使用人民币/英镑报价单位。
- 换汇金额以计划兑换的英镑金额计算。
- 缓存报价、过期报价及异常报价不参与排名。
- 交易口径待核实的银行不参与排名。
- 数字金融平台不参与传统银行排行榜。
- 所有排名均未计入实际交易手续费。
            """
        )
