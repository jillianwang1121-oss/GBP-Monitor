
import streamlit as st
import pandas as pd
import plotly.express as px

from decimal import InvalidOperation

from data_quality import evaluate_rate

from comparison_service import (
    REFERENCE_MODE,
    STRICT_MODE,
    select_comparable_rates
)

from cost_calculator import (
    calculate_exchange_cost,
    compare_cost_scenarios,
    format_result
)


# ============================
# 获取可用于成本估算的银行
# ============================

def get_cost_candidates(
    rates,
    mode=REFERENCE_MODE
):

    candidates = select_comparable_rates(
        rates,
        mode
    )

    results = []

    for raw_rate in candidates:

        rate = dict(raw_rate)

        quality = evaluate_rate(rate)

        rate.update(quality)

        results.append(rate)

    return sorted(
        results,
        key=lambda item: float(
            item["现汇买入价"]
        ),
        reverse=True
    )


# ============================
# 手续费输入组件
# ============================

def render_fee_inputs(prefix):

    a, b, c = st.columns(3)

    fixed = a.number_input(
        "固定手续费 GBP",
        min_value=0.0,
        max_value=1000000.0,
        value=None,
        step=1.0,
        format="%.2f",
        placeholder="请输入费用",
        key=f"{prefix}_fixed"
    )

    percent = b.number_input(
        "比例手续费 %",
        min_value=0.0,
        max_value=100.0,
        value=None,
        step=0.1,
        format="%.4f",
        placeholder="请输入比例",
        key=f"{prefix}_percent"
    )

    receiver = c.number_input(
        "收款方费用 CNY",
        min_value=0.0,
        max_value=10000000.0,
        value=None,
        step=10.0,
        format="%.2f",
        placeholder="请输入费用",
        key=f"{prefix}_receiver"
    )

    return fixed, percent, receiver


# ============================
# 展示报价质量
# ============================

def show_quote_information(rate):

    quality = rate["数据质量"]

    st.caption(
        f"报价质量：{quality}"
    )

    quote_time = (
        rate.get("报价时间")
        or "未公开"
    )

    st.caption(
        f"银行报价时间：{quote_time}"
    )

    collected = (
        rate.get("采集时间")
        or "未知"
    )

    st.caption(
        f"采集时间：{collected}（北京时间）"
    )

    if quality != "基础检查通过":

        st.warning(
            "该报价存在延迟或时效未知问题，"
            "计算结果仅供情景参考。"
        )

    source = rate.get("数据来源")

    if source:

        st.link_button(
            "查看银行官方报价",
            source
        )


# ============================
# 展示单笔计算结果
# ============================

def render_cost_result(raw_result):

    result = format_result(
        raw_result
    )

    st.divider()

    st.subheader("换汇成本估算结果")

    a, b, c, d = st.columns(4)

    a.metric(
        "预计净到账",
        f"¥{result['净到账CNY']:,.2f}"
    )

    b.metric(
        "有效换汇汇率",
        f"{result['有效汇率']:.5f}"
    )

    c.metric(
        "综合费用",
        f"¥{result['综合费用CNY']:,.2f}"
    )

    d.metric(
        "综合费用率",
        f"{result['综合费用率']:.4f}%"
    )

    left, right = st.columns(2)

    with left:

        st.subheader("资金计算明细")

        details = [
            {
                "项目": "原始换汇本金",
                "金额": (
                    f"£{result['换汇本金GBP']:,.2f}"
                )
            },
            {
                "项目": "固定手续费",
                "金额": (
                    f"£{result['固定手续费GBP']:,.2f}"
                )
            },
            {
                "项目": "比例手续费",
                "金额": (
                    f"£{result['比例手续费GBP']:,.2f}"
                )
            },
            {
                "项目": "英镑手续费合计",
                "金额": (
                    f"£{result['英镑手续费合计']:,.2f}"
                )
            },
            {
                "项目": "实际兑换本金",
                "金额": (
                    f"£{result['实际兑换本金GBP']:,.2f}"
                )
            },
            {
                "项目": "未扣费人民币金额",
                "金额": (
                    f"¥{result['未扣费金额CNY']:,.2f}"
                )
            },
            {
                "项目": "收款方费用",
                "金额": (
                    f"¥{result['收款方费用CNY']:,.2f}"
                )
            },
            {
                "项目": "预计净到账",
                "金额": (
                    f"¥{result['净到账CNY']:,.2f}"
                )
            }
        ]

        st.dataframe(
            pd.DataFrame(details),
            hide_index=True,
            width="stretch"
        )

    with right:

        st.subheader("手续费构成")

        rate = raw_result["参考汇率"]

        fee_data = pd.DataFrame([
            {
                "费用类型": "固定手续费",
                "金额CNY": float(
                    raw_result["固定手续费GBP"]
                    * rate
                )
            },
            {
                "费用类型": "比例手续费",
                "金额CNY": float(
                    raw_result["比例手续费GBP"]
                    * rate
                )
            },
            {
                "费用类型": "收款方费用",
                "金额CNY": float(
                    raw_result["收款方费用CNY"]
                )
            }
        ])

        if fee_data["金额CNY"].sum() == 0:

            st.success(
                "当前输入方案的手续费为0。"
            )

            st.caption(
                "该结果基于用户输入，"
                "不代表银行确认免收手续费。"
            )

        else:

            fee_data = fee_data[
                fee_data["金额CNY"] > 0
            ]

            fig = px.pie(
                fee_data,
                names="费用类型",
                values="金额CNY",
                hole=0.60,
                color="费用类型",
                color_discrete_map={
                    "固定手续费": "#64748B",
                    "比例手续费": "#EAB308",
                    "收款方费用": "#6366F1"
                }
            )

            fig.update_traces(
                textinfo="percent+label"
            )

            fig.add_annotation(
                text=(
                    f"¥{result['综合费用CNY']:,.2f}"
                ),
                x=0.5,
                y=0.5,
                showarrow=False,
                font_size=18
            )

            fig.update_layout(
                height=330,
                margin=dict(
                    l=10,
                    r=10,
                    t=20,
                    b=10
                ),
                legend=dict(
                    orientation="h",
                    y=-0.15
                )
            )

            st.plotly_chart(
                fig,
                width="stretch",
                key="single_cost_chart"
            )

    st.caption(
        "金额使用Decimal进行高精度计算。"
        "独立显示的金额可能存在一分钱的舍入差异。"
    )


# ============================
# 单笔换汇成本计算
# ============================

def render_single_calculator(
    candidates,
    amount
):

    rate_map = {
        rate["银行"]: rate
        for rate in candidates
    }

    bank = st.selectbox(
        "选择换汇银行",
        list(rate_map.keys()),
        key="cost_single_bank"
    )

    selected = rate_map[bank]

    a, b = st.columns(2)

    a.metric(
        "计划换汇本金",
        f"£{amount:,.2f}"
    )

    b.metric(
        "银行参考汇率",
        f"{selected['现汇买入价']:.5f}"
    )

    show_quote_information(
        selected
    )

    st.markdown("**填写手续费**")

    st.caption(
        "费用尚未确认时请保留空白。"
        "只有明确免收的费用才填写0。"
    )

    fixed, percent, receiver = (
        render_fee_inputs(
            f"single_{bank}"
        )
    )

    if any(
        value is None
        for value in [
            fixed,
            percent,
            receiver
        ]
    ):

        st.info(
            "请填写全部三项费用后查看计算结果。"
        )

        return

    try:

        result = calculate_exchange_cost(
            amount_gbp=amount,
            exchange_rate=selected[
                "现汇买入价"
            ],
            fixed_fee_gbp=fixed,
            percentage_fee=percent,
            receiver_fee_cny=receiver
        )

    except (
        ValueError,
        InvalidOperation
    ) as error:

        st.error(str(error))

        return

    render_cost_result(result)


# ============================
# 多银行费用方案比较
# ============================

def render_multi_calculator(
    candidates,
    amount
):

    st.subheader("多银行净到账方案比较")

    st.caption(
        "使用相同换汇本金，"
        "分别填写每家银行的假设费用。"
    )

    rate_map = {
        rate["银行"]: rate
        for rate in candidates
    }

    if len(rate_map) < 2:

        st.info(
            "当前符合条件的银行不足两家，"
            "无法进行多银行成本比较。"
        )

        return

    selected_banks = st.multiselect(
        "选择需要比较的银行",
        options=list(rate_map.keys()),
        default=list(rate_map.keys())[:2],
        key="cost_multi_banks"
    )

    if len(selected_banks) < 2:

        st.info(
            "请至少选择两家银行。"
        )

        return

    scenarios = []

    incomplete_banks = []

    for bank in selected_banks:

        rate = rate_map[bank]

        with st.container(border=True):

            st.markdown(f"**{bank}**")

            st.metric(
                "参考汇率",
                f"{rate['现汇买入价']:.5f}"
            )

            st.caption(
                f"报价质量：{rate['数据质量']}"
            )

            st.caption(
                "报价时间："
                + str(
                    rate.get("报价时间")
                    or "未公开"
                )
            )

            fixed, percent, receiver = (
                render_fee_inputs(
                    f"multi_{bank}"
                )
            )

            if any(
                value is None
                for value in [
                    fixed,
                    percent,
                    receiver
                ]
            ):

                incomplete_banks.append(
                    bank
                )

                continue

            scenarios.append({
                "方案名称": bank,
                "参考汇率": rate[
                    "现汇买入价"
                ],
                "固定手续费GBP": fixed,
                "比例手续费百分比": percent,
                "收款方费用CNY": receiver
            })

    if incomplete_banks:

        st.warning(
            "以下银行费用尚未填写完整："
            + "、".join(incomplete_banks)
        )

        st.caption(
            "为避免不完整数据导致误导性排名，"
            "请填写所有已选银行的费用。"
        )

        return

    results, errors = (
        compare_cost_scenarios(
            amount,
            scenarios
        )
    )

    if errors:

        for name, error in errors.items():

            st.error(
                f"{name}：{error}"
            )

        st.info(
            "请修正异常费用后重新比较。"
        )

        return

    if len(results) < 2:

        st.info(
            "有效成本方案不足两个。"
        )

        return

    formatted = [
        format_result(result)
        for result in results
    ]

    df = pd.DataFrame(formatted)

    df["报价质量"] = [
        rate_map[name]["数据质量"]
        for name in df["方案名称"]
    ]

    best = formatted[0]

    difference = (
        results[0]["净到账CNY"]
        - results[-1]["净到账CNY"]
    )

    st.divider()

    st.subheader("假设费用方案比较结果")

    if (
        results[0]["净到账CNY"]
        == results[1]["净到账CNY"]
    ):

        st.info(
            "存在并列最高净到账金额的方案。"
        )

    a, b, c = st.columns(3)

    a.metric(
        "首位估算方案",
        best["方案名称"]
    )

    b.metric(
        "最高净到账估算",
        f"¥{best['净到账CNY']:,.2f}"
    )

    c.metric(
        "样本最大到账差额",
        f"¥{difference:,.2f}"
    )

    columns = [
        "排名",
        "方案名称",
        "参考汇率",
        "英镑手续费合计",
        "收款方费用CNY",
        "综合费用CNY",
        "净到账CNY",
        "有效汇率",
        "综合费用率",
        "与首位净到账差额CNY",
        "报价质量"
    ]

    st.dataframe(
        df[columns],
        hide_index=True,
        width="stretch",
        column_config={
            "参考汇率":
                st.column_config.NumberColumn(
                    format="%.5f"
                ),
            "有效汇率":
                st.column_config.NumberColumn(
                    format="%.5f"
                ),
            "净到账CNY":
                st.column_config.NumberColumn(
                    format="¥%.2f"
                ),
            "综合费用CNY":
                st.column_config.NumberColumn(
                    format="¥%.2f"
                ),
            "综合费用率":
                st.column_config.NumberColumn(
                    format="%.4f%%"
                )
        }
    )

    fig = px.bar(
        df,
        x="方案名称",
        y="净到账CNY",
        color="方案名称",
        text_auto=".2f"
    )

    fig.update_layout(
        showlegend=False,
        height=380,
        xaxis_title=None,
        yaxis_title="预计净到账人民币 CNY"
    )

    fig.update_yaxes(
        rangemode="tozero"
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="multi_cost_chart"
    )

    st.warning(
        "此排序仅基于用户输入的假设费用，"
        "不代表银行官方收费或实际最优交易方案。"
    )


# ============================
# 成本计算主面板
# ============================

def render_cost_panel(
    rates,
    amount,
    is_sell=True,
    comparison_mode=REFERENCE_MODE
):

    st.divider()

    st.header("💰 换汇成本决策中心")

    st.caption(
        "FX Cost & Net Proceeds Calculator"
    )

    if not is_sell:

        st.info(
            "当前版本仅支持英镑结汇 GBP → CNY。"
            "人民币购汇成本计算将在后续扩展。"
        )

        return

    st.caption(
        "费用扣除方式：从换汇本金中扣除。"
    )

    st.caption(
        f"当前比价模式：{comparison_mode}"
    )

    candidates = get_cost_candidates(
        rates,
        comparison_mode
    )

    if not candidates:

        st.warning(
            "当前模式下没有符合条件的银行报价。"
        )

        return

    st.info(
        "所有费用均需用户手动填写。"
        "未知费用不会自动按0计算。"
        "计算结果仅为情景估算。"
    )

    tab1, tab2 = st.tabs([
        "单笔换汇计算",
        "多银行成本比较"
    ])

    with tab1:

        render_single_calculator(
            candidates,
            amount
        )

    with tab2:

        render_multi_calculator(
            candidates,
            amount
        )

    with st.expander(
        "查看换汇成本计算规则"
    ):

        st.markdown("""
- 比例手续费 = 换汇本金 × 手续费比例
- 英镑手续费 = 固定费用 + 比例费用
- 实际兑换本金 = 换汇本金 − 英镑手续费
- 净到账金额 = 实际兑换本金 × 汇率 − 收款费用
- 有效汇率 = 净到账金额 ÷ 原始换汇本金
- 综合费用率 = 综合费用 ÷ 未扣费兑换金额 × 100%
        """)

        st.caption(
            "实际交易可能涉及额外中转行费用、"
            "账户套餐费用及不同扣费方式。"
            "请以金融机构最终交易确认为准。"
        )
