
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import streamlit as st
import pandas as pd
import plotly.express as px


CHINA_TZ = ZoneInfo("Asia/Shanghai")

DB_PATH = Path(__file__).parent / "rates.db"

CHART_COLORS = [
    "#087F5B",
    "#3B82F6",
    "#D97706",
    "#8B5CF6",
    "#0891B2",
    "#DB2777",
    "#64748B",
    "#DC2626"
]

TIME_RANGES = {
    "最近6小时": 6,
    "最近24小时": 24,
    "最近3天": 72,
    "最近7天": 168,
    "最近30天": 720
}


# =====================================
# 1. 读取历史数据库
# =====================================

def load_history_data(hours=24):

    if not DB_PATH.exists():
        raise FileNotFoundError(
            "未找到历史数据库 rates.db"
        )

    now = datetime.now(CHINA_TZ)

    start_time = now - timedelta(
        hours=hours
    )

    query = """
        SELECT
            bank,
            buy_rate,
            sell_rate,
            quote_time,
            collected_at,
            source
        FROM exchange_rates
        ORDER BY collected_at ASC, id ASC
    """

    # 使用只读模式，不修改数据库
    with sqlite3.connect(
        DB_PATH.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    ) as connection:

        df = pd.read_sql_query(
            query,
            connection
        )

    if df.empty:
        return df

    def parse_time(value):

        try:

            timestamp = pd.Timestamp(value)

            if pd.isna(timestamp):
                return pd.NaT

            if timestamp.tzinfo is None:

                return timestamp.tz_localize(
                    CHINA_TZ
                )

            return timestamp.tz_convert(
                CHINA_TZ
            )

        except Exception:

            return pd.NaT

    df["collected_at"] = (
        df["collected_at"].map(parse_time)
    )

    df = df.dropna(
        subset=["collected_at"]
    )

    if df.empty:
        return df

    df = df[
        (df["collected_at"] >= start_time)
        &
        (df["collected_at"] <= now)
    ].copy()

    for column in [
        "buy_rate",
        "sell_rate"
    ]:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    return df.sort_values(
        "collected_at",
        kind="stable"
    ).reset_index(drop=True)


# =====================================
# 2. 构建历史统计报告
# =====================================

def build_history_statistics(
    df,
    rate_col
):

    rows = []

    for bank, group in df.groupby("bank"):

        group = group.sort_values(
            "collected_at",
            kind="stable"
        )

        values = group[
            rate_col
        ].dropna()

        if values.empty:
            continue

        first = float(values.iloc[0])
        latest = float(values.iloc[-1])
        highest = float(values.max())
        lowest = float(values.min())
        average = float(values.mean())

        change = None
        change_percent = None
        price_range = None

        if len(values) >= 2:

            change = latest - first

            change_percent = (
                change / first * 100
                if first > 0
                else None
            )

            price_range = highest - lowest

        rows.append({
            "银行": bank,
            "记录数量": len(values),
            "首条报价": first,
            "最新报价": latest,
            "最高报价": highest,
            "最低报价": lowest,
            "平均报价": average,
            "首末变化": change,
            "变化幅度": change_percent,
            "期间报价差": price_range
        })

    return pd.DataFrame(rows)


# =====================================
# 3. 核心历史统计指标
# =====================================

def render_history_metrics(
    statistics,
    focus_bank
):

    selected = statistics[
        statistics["银行"] == focus_bank
    ]

    if selected.empty:
        return

    row = selected.iloc[0]

    st.caption(
        f"核心统计对象：{focus_bank}"
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "最新历史报价",
        f"{row['最新报价']:.5f}"
    )

    b.metric(
        "期间最高值",
        f"{row['最高报价']:.5f}"
    )

    c.metric(
        "期间最低值",
        f"{row['最低报价']:.5f}"
    )

    change = row["变化幅度"]

    d.metric(
        "期间变化幅度",
        f"{change:+.4f}%"
        if pd.notna(change)
        else "暂无"
    )

    e, f, g = st.columns(3)

    e.metric(
        "期间平均报价",
        f"{row['平均报价']:.5f}"
    )

    price_range = row["期间报价差"]

    f.metric(
        "期间报价差",
        f"{price_range:.5f}"
        if pd.notna(price_range)
        else "暂无"
    )

    g.metric(
        "有效历史记录",
        f"{int(row['记录数量']):,}"
    )

    st.caption(
        "变化幅度根据所选时间范围内"
        "首条与末条有效历史记录计算，"
        "不代表完整市场涨跌幅。"
    )


# =====================================
# 4. 多银行历史走势图
# =====================================

def render_history_chart(
    df,
    rate_col,
    is_sell
):

    st.subheader("多银行历史汇率走势")

    chart_data = df.copy()

    chart_data["北京时间"] = (
        chart_data["collected_at"]
        .dt.tz_convert(CHINA_TZ)
        .dt.tz_localize(None)
    )

    chart_data = chart_data.rename(
        columns={
            "bank": "银行",
            rate_col: "历史汇率"
        }
    )

    fig = px.line(
        chart_data,
        x="北京时间",
        y="历史汇率",
        color="银行",
        markers=True,
        color_discrete_sequence=CHART_COLORS
    )

    highest = float(
        chart_data["历史汇率"].max()
    )

    lowest = float(
        chart_data["历史汇率"].min()
    )

    padding = max(
        (highest - lowest) * 0.15,
        0.0005
    )

    fig.update_traces(
        line=dict(width=2.5),
        marker=dict(size=4),
        connectgaps=False,
        hovertemplate=(
            "时间：%{x|%Y-%m-%d %H:%M:%S}"
            "<br>历史汇率：%{y:.5f}"
        )
    )

    fig.update_layout(
        template="plotly_white",
        height=430,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#64748B"),
        margin=dict(
            l=20,
            r=25,
            t=30,
            b=25
        ),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0
        ),
        legend_title_text="",
        xaxis_title="采集时间（北京时间）",
        yaxis_title=(
            "现汇买入价 CNY/GBP"
            if is_sell
            else "现汇卖出价 CNY/GBP"
        )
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
        showgrid=False,
        rangeslider_visible=True
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="history_workspace_chart"
    )

    counts = chart_data.groupby(
        "银行"
    )["历史汇率"].count()

    unique_counts = chart_data.groupby(
        "银行"
    )["历史汇率"].nunique()

    flat_banks = [
        bank
        for bank in counts.index
        if counts[bank] >= 2
        and unique_counts[bank] == 1
    ]

    single_banks = [
        bank
        for bank in counts.index
        if counts[bank] == 1
    ]

    if flat_banks:

        st.info(
            "以下银行在所选范围内的"
            "已采集报价保持不变："
            + "、".join(flat_banks)
        )

    if single_banks:

        st.info(
            "以下银行仅有一条有效记录，"
            "暂不能判断变化趋势："
            + "、".join(single_banks)
        )

    st.caption(
        "横轴为系统采集时间，"
        "并非银行报价发布时间。"
        "纵轴采用局部汇率范围。"
        "连线仅用于连接已采集记录，"
        "不代表期间连续实时行情。"
    )


# =====================================
# 5. 多银行统计对比表
# =====================================

def render_statistics_table(
    statistics
):

    st.subheader("银行历史统计对比")

    display = statistics.copy()

    rate_columns = [
        "首条报价",
        "最新报价",
        "最高报价",
        "最低报价",
        "平均报价",
        "首末变化",
        "期间报价差"
    ]

    column_config = {
        column: st.column_config.NumberColumn(
            format="%.5f"
        )
        for column in rate_columns
    }

    column_config["变化幅度"] = (
        st.column_config.NumberColumn(
            format="%.4f%%"
        )
    )

    st.dataframe(
        display,
        hide_index=True,
        width="stretch",
        column_config=column_config
    )

    st.caption(
        "各银行的采集时间及记录数量"
        "可能不同，统计结果不代表"
        "完全同步的银行报价比较。"
    )


# =====================================
# 6. 历史报价变化分析
# =====================================

def render_change_chart(statistics):

    st.subheader("期间汇率变化幅度")

    chart_data = statistics.dropna(
        subset=["变化幅度"]
    ).copy()

    if chart_data.empty:

        st.info(
            "至少需要同一家银行的"
            "两条有效历史记录，"
            "才能计算期间变化幅度。"
        )

        return

    chart_data["变化方向"] = (
        chart_data["变化幅度"].apply(
            lambda value:
                "上涨" if value > 0
                else "下跌" if value < 0
                else "持平"
        )
    )

    chart_data = chart_data.sort_values(
        "变化幅度",
        ascending=False
    )

    fig = px.bar(
        chart_data,
        x="银行",
        y="变化幅度",
        color="变化方向",
        text_auto=".4f",
        color_discrete_map={
            "上涨": "#087F5B",
            "下跌": "#DC2626",
            "持平": "#94A3B8"
        }
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False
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
        yaxis_title="首末变化幅度",
        font=dict(color="#64748B"),
        legend_title_text=""
    )

    fig.update_yaxes(
        ticksuffix="%",
        rangemode="tozero",
        gridcolor="#E2E8F0",
        zeroline=True,
        zerolinecolor="#94A3B8"
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="history_change_chart"
    )

    st.caption(
        "绿色表示报价数值上涨，"
        "红色表示报价数值下跌，"
        "并不直接表示换汇收益或亏损。"
    )


# =====================================
# 7. 历史记录与CSV导出
# =====================================

def render_history_export(
    df,
    statistics
):

    st.subheader("历史数据与报告导出")

    export_data = df[[
        "bank",
        "buy_rate",
        "sell_rate",
        "quote_time",
        "collected_at",
        "source"
    ]].copy()

    export_data = export_data.rename(
        columns={
            "bank": "银行",
            "buy_rate": "现汇买入价",
            "sell_rate": "现汇卖出价",
            "quote_time": "报价时间",
            "collected_at": "采集时间",
            "source": "数据来源"
        }
    )

    export_data["采集时间"] = (
        export_data["采集时间"]
        .dt.strftime("%Y-%m-%d %H:%M:%S")
    )

    export_data = export_data.sort_values(
        "采集时间",
        ascending=False
    )

    st.caption(
        f"当前筛选范围内共有 "
        f"{len(export_data):,} 条记录。"
        "采集时间为北京时间。"
    )

    with st.expander(
        "查看历史报价明细"
    ):

        st.dataframe(
            export_data,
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
                        "官方来源"
                    )
            }
        )

    date_string = datetime.now(
        CHINA_TZ
    ).strftime("%Y%m%d")

    left, right = st.columns(2)

    with left:

        st.download_button(
            "下载历史报价 CSV",
            data=export_data.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name=(
                f"GBP_history_{date_string}.csv"
            ),
            mime="text/csv",
            key="download_history_data",
            width="stretch"
        )

    with right:

        st.download_button(
            "下载统计分析 CSV",
            data=statistics.to_csv(
                index=False,
                float_format="%.5f"
            ).encode("utf-8-sig"),
            file_name=(
                f"GBP_statistics_{date_string}.csv"
            ),
            mime="text/csv",
            key="download_history_statistics",
            width="stretch"
        )


# =====================================
# 8. 历史工作台统一入口
# =====================================

def render_history_workspace(settings):

    is_sell = settings["is_sell"]

    rate_col = (
        "buy_rate"
        if is_sell
        else "sell_rate"
    )

    st.caption(
        "HISTORICAL ANALYTICS"
        " · 银行历史报价分析"
    )

    st.info(
        "历史数据来自本地SQLite数据库，"
        "仅代表系统已保存的银行报价，"
        "不代表统一市场中间价。"
    )

    with st.container(border=True):

        st.subheader("历史分析设置")

        st.caption(
            "当前分析方向："
            + (
                "GBP → CNY · 现汇买入价"
                if is_sell
                else "CNY → GBP · 现汇卖出价"
            )
        )

        time_range = st.radio(
            "选择时间范围",
            list(TIME_RANGES.keys()),
            index=1,
            horizontal=True,
            key="history_workspace_period"
        )

        hours = TIME_RANGES[time_range]

        try:

            df = load_history_data(hours)

        except Exception as error:

            st.error(
                "历史数据读取失败："
                + str(error)
            )

            return

        if df.empty:

            st.warning(
                "当前时间范围内暂无历史记录，"
                "请尝试扩大时间范围。"
            )

            return

        df = df[
            df[rate_col].between(3, 20)
        ].copy()

        if df.empty:

            st.warning(
                "当前范围内暂无有效汇率记录。"
            )

            return

        banks = sorted(
            df["bank"].dropna().unique().tolist()
        )

        default_banks = (
            ["农业银行"]
            if "农业银行" in banks
            else banks[:1]
        )

        selection_key = (
            f"history_banks_{hours}_{rate_col}"
        )

        selected_banks = st.multiselect(
            "选择分析银行",
            options=banks,
            default=default_banks,
            key=selection_key
        )

        if not selected_banks:

            st.info(
                "请至少选择一家银行。"
            )

            return

        selected_data = df[
            df["bank"].isin(selected_banks)
        ].copy()

        statistics = build_history_statistics(
            selected_data,
            rate_col
        )

        if statistics.empty:

            st.warning(
                "暂无可用于统计的历史报价。"
            )

            return

        focus_bank = st.selectbox(
            "核心统计银行",
            options=selected_banks,
            key=(
                f"history_focus_{hours}_"
                f"{rate_col}"
            )
        )

    st.divider()

    render_history_metrics(
        statistics,
        focus_bank
    )

    st.divider()

    with st.container(border=True):

        render_history_chart(
            selected_data,
            rate_col,
            is_sell
        )

    st.divider()

    with st.container(border=True):

        render_statistics_table(
            statistics
        )

    st.divider()

    with st.container(border=True):

        render_change_chart(
            statistics
        )

    st.divider()

    with st.container(border=True):

        render_history_export(
            selected_data,
            statistics
        )

    with st.expander("历史数据分析说明"):

        st.markdown(
            """
- 历史报价使用人民币/英镑作为单位。
- 最高值和最低值仅代表已保存记录。
- 平均值为有效采集记录的算术平均值。
- 变化幅度为首末报价的相对变化。
- 不人为补充或生成缺失的历史报价。
- 单条记录不用于计算变化幅度。
- 历史数据不用于预测未来汇率。
- 历史记录保留原有采集规则下的数据。
- 本页面只读取数据库，不写入历史记录。
            """
        )
