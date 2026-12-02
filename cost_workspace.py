
import streamlit as st

from cost_panel import render_cost_panel

from comparison_service import (
    build_ranking,
    STRICT_MODE
)

from data_quality import evaluate_rate

from rates_service import BANK_COUNT


# =====================================
# 1. 换汇计划摘要
# =====================================

def render_exchange_summary(
    rates,
    settings
):

    amount = float(settings["amount"])
    is_sell = settings["is_sell"]
    mode = settings["comparison_mode"]

    ranking = build_ranking(
        rates,
        is_sell=is_sell,
        mode=mode
    )

    with st.container(border=True):

        st.subheader("当前换汇计划")

        a, b, c, d = st.columns(4)

        a.metric(
            "计划换汇本金",
            f"£{amount:,.2f}"
        )

        b.metric(
            "换汇方向",
            "GBP → CNY"
            if is_sell
            else "CNY → GBP"
        )

        c.metric(
            "可用候选银行",
            f"{len(ranking)} / {BANK_COUNT}"
        )

        d.metric(
            "比价模式",
            "严格比价"
            if mode == STRICT_MODE
            else "参考比价"
        )

        if ranking:

            best = ranking[0]

            rate_col = (
                "现汇买入价"
                if is_sell
                else "现汇卖出价"
            )

            fx = float(best[rate_col])

            quality = evaluate_rate(best)

            st.divider()

            left, right = st.columns(2)

            with left:

                st.caption("当前报价排序首位")

                st.subheader(best["银行"])

                st.metric(
                    "候选汇率 CNY/GBP",
                    f"{fx:.5f}"
                )

                st.caption(
                    "报价时效："
                    + quality["报价时效"]
                )

            with right:

                st.metric(
                    "未扣费预计到账"
                    if is_sell
                    else "未计费预计支付",
                    f"¥{amount * fx:,.2f}"
                )

                st.caption(
                    "仅依据参考汇率计算，"
                    "不代表最终成交金额。"
                )

            if quality["报价时效"] != "近期报价":

                st.warning(
                    "当前首位候选报价并非"
                    "已确认的近期报价，"
                    "请在交易前核实银行报价。"
                )

        else:

            st.info(
                "当前模式下暂无符合条件的"
                "银行报价。"
            )


# =====================================
# 2. 费用计算流程
# =====================================

def render_cost_workflow():

    st.subheader("换汇成本分析流程")

    columns = st.columns(4)

    steps = [
        (
            "01",
            "选择报价",
            "从符合条件的银行中选择"
        ),
        (
            "02",
            "填写费用",
            "固定、比例及收款方费用"
        ),
        (
            "03",
            "计算净到账",
            "计算综合成本及有效汇率"
        ),
        (
            "04",
            "比较方案",
            "比较不同方案的净到账金额"
        )
    ]

    for column, step in zip(
        columns,
        steps
    ):

        number, title, description = step

        with column:

            with st.container(border=True):

                st.caption(
                    f"STEP {number}"
                )

                st.markdown(
                    f"**{title}**"
                )

                st.caption(
                    description
                )


# =====================================
# 3. 费用计算规则
# =====================================

def render_cost_rules():

    st.subheader("费用计算规则")

    with st.expander(
        "查看计算公式及费用说明"
    ):

        st.markdown(
            "**1. 未扣费人民币金额**"
        )

        st.latex(
            r"G=A\times R"
        )

        st.markdown(
            "**2. 英镑手续费合计**"
        )

        st.latex(
            r"F=F_{fixed}+A\times\frac{p}{100}"
        )

        st.markdown(
            "**3. 净到账人民币金额**"
        )

        st.latex(
            r"N=(A-F)\times R-F_{receiver}"
        )

        st.markdown(
            "**4. 有效汇率**"
        )

        st.latex(
            r"R_{effective}=\frac{N}{A}"
        )

        st.markdown(
            "**5. 综合费用率**"
        )

        st.latex(
            r"C=\frac{G-N}{G}\times100\%"
        )

        st.markdown(
            """
其中：

- A：计划换汇本金，单位 GBP。
- R：银行参考汇率，单位 CNY/GBP。
- G：未扣费人民币金额。
- F：英镑手续费合计。
- p：比例手续费百分比。
- N：预计净到账人民币金额。
- F_receiver：收款方人民币费用。
            """
        )

        st.info(
            "当前模型假设英镑手续费"
            "从换汇本金中扣除。"
            "如果实际费用另行支付，"
            "计算结果可能不同。"
        )


# =====================================
# 4. 使用注意事项
# =====================================

def render_cost_disclaimer():

    with st.container(border=True):

        st.subheader("费用与报价说明")

        st.markdown(
            """
- 银行汇率来自当前共享报价数据。
- 所有手续费均由用户手动填写。
- 未知费用不能直接视为零费用。
- 只有明确确认无费用时才填写 0。
- 更换本金或银行后，应重新核实费用。
- 缓存及过期报价不参与成本方案排名。
- 数字金融平台暂不参与传统银行成本排名。
- 所有净到账金额均为情景估算。
            """
        )

        st.caption(
            "实际成交汇率、账户优惠、"
            "手续费及中间行费用，"
            "以金融机构最终交易页面为准。"
        )


# =====================================
# 5. 工作台统一入口
# =====================================

def render_cost_workspace(
    rates,
    errors,
    settings,
    updated=None
):

    if updated is not None:

        st.caption(
            "最近银行查询时间："
            + updated.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            + "（北京时间）"
        )

    st.caption(
        "FX COST INTELLIGENCE"
        " · 综合费用与净到账分析"
    )

    render_exchange_summary(
        rates,
        settings
    )

    if not settings["is_sell"]:

        st.info(
            "当前成本计算引擎仅支持"
            " GBP → CNY。"
            "请在左侧切换为英镑结汇方向。"
        )

        render_cost_disclaimer()

        return

    if errors:

        st.warning(
            f"本轮有 {len(errors)} 家银行"
            "采集异常。成本计算仅使用"
            "符合当前比价条件的报价。"
        )

    st.divider()

    render_cost_workflow()

    st.divider()

    render_cost_panel(
        rates=rates,
        amount=settings["amount"],
        is_sell=settings["is_sell"],
        comparison_mode=settings[
            "comparison_mode"
        ]
    )

    st.divider()

    render_cost_rules()

    st.divider()

    render_cost_disclaimer()
