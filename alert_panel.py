
import streamlit as st
import pandas as pd


def render_alert(rates, is_sell, amount):

    st.divider()
    st.subheader("🔔 目标汇率提醒")

    enabled = st.toggle(
        "开启目标汇率监控",
        value=False,
        key="alert_enabled"
    )

    target = st.number_input(
        "设置目标汇率",
        min_value=0.01,
        max_value=100.0,
        value=8.75,
        step=0.01,
        format="%.5f",
        key="alert_target"
    )

    if not enabled:
        st.info("目标汇率监控尚未开启。")
        return

    if not rates:
        st.warning("暂无可用银行报价。")
        return

    df = pd.DataFrame(rates)

    column = "现汇买入价" if is_sell else "现汇卖出价"

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

    df = df.dropna(subset=[column])
    df = df[df[column] > 0]

    if df.empty:
        st.warning("暂无有效汇率。")
        return

    if is_sell:
        best = df.loc[df[column].idxmax()]
    else:
        best = df.loc[df[column].idxmin()]

    current = float(best[column])
    bank = best["银行"]

    if is_sell:
        reached = current >= target
        gap = max(0, target - current)
        expected = amount * target
        currency = "¥"
    else:
        reached = current <= target
        gap = max(0, current - target)
        expected = amount * target
        currency = "¥"

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "当前最优参考汇率",
        f"{current:.5f}"
    )

    c2.metric(
        "距离目标汇率",
        f"{gap:.5f}"
    )

    c3.metric(
        "目标汇率预计到账" if is_sell else "目标汇率预计支付",
        f"{currency}{expected:,.2f}"
    )

    st.write(f"当前样本最优银行：{bank}")

    if reached:
        st.success(
            f"目标汇率已达到！"
            f"{bank}当前参考汇率为{current:.5f}"
        )

        signature = (is_sell, target)

        if st.session_state.get("last_alert") != signature:
            st.toast(
                f"目标汇率已达到：{current:.5f}",
                icon="🔔"
            )
            st.session_state["last_alert"] = signature

    else:
        st.session_state["last_alert"] = None

        st.info(
            f"正在监控，距离目标汇率还差{gap:.5f}。"
        )

    st.caption(
        "当前仅支持网页内提醒。"
        "请保持网页运行并开启自动刷新。"
        "实际成交汇率及手续费以银行为准。"
    )
