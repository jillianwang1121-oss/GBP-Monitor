
import streamlit as st
import pandas as pd
import altair as alt

from database import get_history, get_record_count


def render_history(is_sell=True):

    st.divider()
    st.subheader("📈 历史汇率走势")

    period = st.radio(
        "选择时间范围",
        ["最近24小时", "最近7天", "最近30天"],
        horizontal=True,
        key="history_period"
    )

    hours = {
        "最近24小时": 24,
        "最近7天": 168,
        "最近30天": 720
    }[period]

    history = get_history(hours)

    st.caption(
        f"数据库累计历史记录：{get_record_count()} 条"
    )

    if history.empty:
        st.info("暂无历史数据，请等待系统自动采集。")
        return

    rate_column = "buy_rate" if is_sell else "sell_rate"
    rate_name = "现汇买入参考价" if is_sell else "现汇卖出参考价"

    history = history.copy()

    history["collected_at"] = pd.to_datetime(
        history["collected_at"],
        errors="coerce"
    )

    history["rate"] = pd.to_numeric(
        history[rate_column],
        errors="coerce"
    )

    history = history.dropna(
        subset=["collected_at", "rate"]
    )

    history = history[history["rate"] > 0]

    history = history.sort_values("collected_at")

    if history.empty:
        st.info("当前时间范围内暂无有效汇率。")
        return

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "历史最高汇率",
        f"{history['rate'].max():.5f}"
    )

    col2.metric(
        "历史最低汇率",
        f"{history['rate'].min():.5f}"
    )

    col3.metric(
        "历史平均汇率",
        f"{history['rate'].mean():.5f}"
    )

    chart = alt.Chart(history).mark_line(
        point=True,
        strokeWidth=2.5
    ).encode(
        x=alt.X(
            "collected_at:T",
            title="采集时间（北京时间）"
        ),
        y=alt.Y(
            "rate:Q",
            title=rate_name,
            scale=alt.Scale(zero=False)
        ),
        color=alt.Color(
            "bank:N",
            title="银行",
            scale=alt.Scale(
                domain=["中国银行", "建设银行", "招商银行"],
                range=["#2563EB", "#059669", "#DC2626"]
            )
        ),
        tooltip=[
            alt.Tooltip("bank:N", title="银行"),
            alt.Tooltip(
                "collected_at:T",
                title="采集时间",
                format="%Y-%m-%d %H:%M:%S"
            ),
            alt.Tooltip(
                "rate:Q",
                title="汇率",
                format=".5f"
            )
        ]
    ).properties(
        height=380
    ).interactive()

    st.altair_chart(chart, width="stretch")

    st.caption(
        "仅展示系统实际采集的历史数据。"
        "建设银行为结售汇参考报价，具体交易类型待核实。"
    )

    with st.expander("查看历史汇率明细"):

        display_data = history[
            ["bank", "collected_at", "buy_rate", "sell_rate"]
        ].rename(columns={
            "bank": "银行",
            "collected_at": "采集时间",
            "buy_rate": "买入参考价",
            "sell_rate": "卖出参考价"
        })

        st.dataframe(
            display_data,
            hide_index=True,
            width="stretch"
        )

        csv = display_data.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            label="下载历史汇率 CSV",
            data=csv,
            file_name="GBP_CNY_history.csv",
            mime="text/csv"
        )
