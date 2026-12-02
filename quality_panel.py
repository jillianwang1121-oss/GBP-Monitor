
import streamlit as st
import pandas as pd
import plotly.express as px

from data_quality import evaluate_rate
from comparison_service import can_compare, STRICT_MODE

from rates_service import BANK_COLLECTORS


# ============================
# 数据质量分类及颜色
# ============================

QUALITY_COLORS = {
    "基础检查通过": "#16A34A",
    "延迟报价": "#EAB308",
    "时效未知": "#94A3B8",
    "待核实参考报价": "#F59E0B",
    "过期报价": "#DC2626",
    "缓存报价": "#6366F1",
    "无效数据": "#991B1B",
    "异常价差": "#EA580C",
    "时间异常": "#BE123C",
    "采集失败": "#64748B"
}


# ============================
# 生成质量监控数据
# ============================

def build_quality_report(
    rates,
    errors,
    bank_names=None
):

    if bank_names is None:

        bank_names = list(
            BANK_COLLECTORS.keys()
        )

    rate_map = {
        rate["银行"]: rate
        for rate in rates
    }

    rows = []

    for bank in bank_names:

        rate = rate_map.get(bank)

        error = errors.get(bank)

        # 没有获取到任何报价

        if rate is None:

            rows.append({
                "银行": bank,
                "本次采集状态": "采集失败",
                "数据质量": "采集失败",
                "报价时效": "未知",
                "报价延迟分钟": None,
                "价差百分比": None,
                "现汇买入价": None,
                "现汇卖出价": None,
                "报价时间": None,
                "采集时间": None,
                "采集次数": None,
                "采集耗时秒": None,
                "是否缓存": False,
                "本次采集成功": False,
                "允许严格比价": False,
                "问题说明": (
                    str(error)
                    if error
                    else "未返回报价"
                ),
                "数据来源": None
            })

            continue

        # 重新检查报价质量

        quality = evaluate_rate(rate)

        is_cached = bool(
            rate.get("是否缓存", False)
        )

        live_success = (
            not is_cached
            and bank not in errors
        )

        collection_status = rate.get(
            "本次采集状态",
            "首次成功"
        )

        if is_cached:

            collection_status = "缓存恢复"

        elif not live_success:

            collection_status = "采集异常"

        issues = quality["问题说明"]

        if error:

            issues += (
                "；本次异常：" + str(error)
            )

        rows.append({
            "银行": bank,
            "本次采集状态": collection_status,
            "数据质量": quality["数据质量"],
            "报价时效": quality["报价时效"],
            "报价延迟分钟": quality[
                "报价延迟分钟"
            ],
            "价差百分比": quality[
                "价差百分比"
            ],
            "现汇买入价": rate.get(
                "现汇买入价"
            ),
            "现汇卖出价": rate.get(
                "现汇卖出价"
            ),
            "报价时间": rate.get("报价时间"),
            "采集时间": rate.get("采集时间"),
            "采集次数": rate.get("采集次数"),
            "采集耗时秒": (
                rate.get("采集耗时秒")
                if live_success
                else None
            ),
            "是否缓存": is_cached,
            "本次采集成功": live_success,
            "允许严格比价": (
                can_compare(rate, STRICT_MODE)
                and live_success
            ),
            "问题说明": issues,
            "数据来源": rate.get("数据来源")
        })

    return pd.DataFrame(rows)


# ============================
# 计算质量监控指标
# ============================

def calculate_metrics(report):

    total = len(report)

    if total == 0:

        return {
            "银行总数": 0,
            "采集成功": 0,
            "采集失败": 0,
            "缓存恢复": 0,
            "报价覆盖": 0,
            "严格比价": 0,
            "重试成功": 0,
            "采集成功率": 0,
            "报价覆盖率": 0,
            "严格比价通过率": 0,
            "平均采集耗时": None
        }

    live_count = int(
        report["本次采集成功"].sum()
    )

    cache_count = int(
        report["是否缓存"].sum()
    )

    strict_count = int(
        report["允许严格比价"].sum()
    )

    retry_count = int(
        (
            report["本次采集成功"]
            & (
                report["本次采集状态"]
                == "重试成功"
            )
        ).sum()
    )

    coverage = live_count + cache_count

    durations = pd.to_numeric(
        report["采集耗时秒"],
        errors="coerce"
    ).dropna()

    average_duration = (
        round(float(durations.mean()), 2)
        if not durations.empty
        else None
    )

    return {
        "银行总数": total,
        "采集成功": live_count,
        "采集失败": total - live_count,
        "缓存恢复": cache_count,
        "报价覆盖": coverage,
        "严格比价": strict_count,
        "重试成功": retry_count,
        "采集成功率": round(
            live_count / total * 100,
            2
        ),
        "报价覆盖率": round(
            coverage / total * 100,
            2
        ),
        "严格比价通过率": round(
            strict_count / total * 100,
            2
        ),
        "平均采集耗时": average_duration
    }


# ============================
# 网页质量监控面板
# ============================

def render_quality_panel(rates, errors):

    st.divider()

    st.header("🛡️ 数据质量监控中心")

    st.caption(
        "Data Quality & Source Health"
    )

    st.caption(
        "独立监控银行采集状态、报价时效、"
        "数值有效性及缓存恢复情况。"
    )

    report = build_quality_report(
        rates,
        errors
    )

    metrics = calculate_metrics(report)

    total = metrics["银行总数"]

    if total == 0:

        st.warning("暂无已配置银行")

        return

    # 第一行核心指标

    a, b, c, d = st.columns(4)

    a.metric(
        "本次采集成功率",
        f"{metrics['采集成功率']:.1f}%"
    )

    a.caption(
        f"{metrics['采集成功']}/{total} 家"
    )

    b.metric(
        "报价覆盖率",
        f"{metrics['报价覆盖率']:.1f}%"
    )

    b.caption(
        f"{metrics['报价覆盖']}/{total} 家"
    )

    c.metric(
        "严格比价通过",
        f"{metrics['严格比价']} 家"
    )

    c.caption(
        f"通过率 "
        f"{metrics['严格比价通过率']:.1f}%"
    )

    d.metric(
        "缓存恢复",
        f"{metrics['缓存恢复']} 家"
    )

    d.caption(
        "仅供参考，不参与推荐"
    )

    # 第二行运行指标

    e, f, g = st.columns(3)

    e.metric(
        "采集失败",
        f"{metrics['采集失败']} 家"
    )

    f.metric(
        "重试成功",
        f"{metrics['重试成功']} 家"
    )

    average = metrics["平均采集耗时"]

    g.metric(
        "单家平均采集耗时",
        f"{average:.2f}s"
        if average is not None
        else "暂无"
    )

    st.caption(
        "采集成功率不包含缓存恢复。"
        "报价覆盖率包含缓存报价，"
        "不代表所有报价均可用于交易比较。"
    )

    if metrics["采集失败"] > 0:

        st.warning(
            f"本次有{metrics['采集失败']}家"
            f"银行未成功获取新报价，"
            f"其中{metrics['缓存恢复']}家"
            f"已恢复历史缓存。"
        )

    if metrics["严格比价"] < 2:

        st.info(
            "当前严格比价候选不足两家，"
            "无法形成有效的多银行比较。"
        )

    st.divider()

    # ========================
    # 数据质量分布
    # ========================

    left, right = st.columns(2)

    with left:

        st.subheader("数据质量分布")

        distribution = (
            report["数据质量"]
            .value_counts()
            .rename_axis("质量分类")
            .reset_index(name="银行数量")
        )

        fig = px.pie(
            distribution,
            names="质量分类",
            values="银行数量",
            hole=0.62,
            color="质量分类",
            color_discrete_map=QUALITY_COLORS
        )

        fig.update_traces(
            textposition="inside",
            textinfo="value+percent"
        )

        fig.add_annotation(
            text=f"{total}家",
            x=0.5,
            y=0.5,
            showarrow=False,
            font_size=24
        )

        fig.update_layout(
            height=350,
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
            key="quality_distribution_chart"
        )

    # ========================
    # 采集性能分析
    # ========================

    with right:

        st.subheader("银行采集耗时")

        performance = report[
            report["本次采集成功"]
        ].copy()

        performance["采集耗时秒"] = (
            pd.to_numeric(
                performance["采集耗时秒"],
                errors="coerce"
            )
        )

        performance = performance.dropna(
            subset=["采集耗时秒"]
        )

        performance = performance.sort_values(
            "采集耗时秒",
            ascending=True
        )

        if performance.empty:

            st.info("暂无有效采集耗时数据")

        else:

            fig = px.bar(
                performance,
                x="采集耗时秒",
                y="银行",
                orientation="h",
                color="本次采集状态",
                text_auto=".2f",
                color_discrete_map={
                    "首次成功": "#64748B",
                    "重试成功": "#F59E0B"
                }
            )

            fig.update_layout(
                height=350,
                xaxis_title="耗时（秒）",
                yaxis_title=None,
                margin=dict(
                    l=10,
                    r=10,
                    t=20,
                    b=10
                ),
                legend=dict(
                    orientation="h",
                    y=-0.2
                )
            )

            st.plotly_chart(
                fig,
                width="stretch",
                key="quality_performance_chart"
            )

    # ========================
    # 银行状态筛选
    # ========================

    st.subheader("银行数据源健康状态")

    filter_option = st.radio(
        "筛选数据源",
        [
            "全部银行",
            "严格比价通过",
            "需要关注",
            "采集失败",
            "缓存恢复"
        ],
        horizontal=True,
        key="quality_filter"
    )

    filtered = report.copy()

    if filter_option == "严格比价通过":

        filtered = filtered[
            filtered["允许严格比价"]
        ]

    elif filter_option == "需要关注":

        filtered = filtered[
            ~filtered["允许严格比价"]
        ]

    elif filter_option == "采集失败":

        filtered = filtered[
            ~filtered["本次采集成功"]
        ]

    elif filter_option == "缓存恢复":

        filtered = filtered[
            filtered["是否缓存"]
        ]

    st.caption(
        f"当前显示 {len(filtered)} 家银行"
    )

    columns = [
        "银行",
        "本次采集状态",
        "数据质量",
        "报价时效",
        "报价延迟分钟",
        "价差百分比",
        "采集次数",
        "采集耗时秒",
        "允许严格比价"
    ]

    st.dataframe(
        filtered[columns],
        hide_index=True,
        width="stretch",
        column_config={
            "报价延迟分钟":
                st.column_config.NumberColumn(
                    format="%.2f"
                ),
            "价差百分比":
                st.column_config.NumberColumn(
                    format="%.4f%%"
                ),
            "采集耗时秒":
                st.column_config.NumberColumn(
                    format="%.2f"
                ),
            "允许严格比价":
                st.column_config.CheckboxColumn(
                    "严格比价候选"
                )
        }
    )

    # ========================
    # 数据质量详情
    # ========================

    with st.expander(
        "查看完整数据质量报告"
    ):

        st.dataframe(
            filtered,
            hide_index=True,
            width="stretch"
        )

    # ========================
    # 异常日志
    # ========================

    if errors:

        with st.expander(
            f"本次采集异常日志（{len(errors)}家）",
            expanded=False
        ):

            for bank, error in errors.items():

                st.markdown(f"**{bank}**")

                st.code(
                    str(error),
                    language="text"
                )

    with st.expander("了解数据质量判断规则"):

        st.markdown("""
- 近期报价：报价时间距离当前不超过30分钟。
- 延迟报价：超过30分钟但不超过24小时。
- 过期报价：超过24小时。
- 时效未知：缺少完整、可识别的报价时间。
- 异常价差：买卖价差超过预设5%阈值。
- 缓存报价：本次采集失败后恢复的历史报价。
- 待核实参考报价：交易口径、单位或时效尚未确认。
        """)

        st.caption(
            "以上为平台自定义质量规则，"
            "并非银行官方实时性标准。"
            "周末及节假日可能出现报价延迟。"
            "基础检查通过不代表实际成交价格已经核实。"
        )
