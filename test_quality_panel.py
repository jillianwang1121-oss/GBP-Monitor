
import streamlit as st

from rates_service import get_live_rates

from quality_panel import (
    render_quality_panel,
    build_quality_report,
    calculate_metrics
)


st.set_page_config(
    page_title="数据质量监控测试",
    page_icon="🛡️",
    layout="wide"
)

st.title("GBP Monitor V2.4")

st.caption("数据质量监控中心独立测试")


@st.cache_data(ttl=120, show_spinner=False)
def load_test_rates():

    return get_live_rates()


if st.button("重新采集银行报价"):

    load_test_rates.clear()


with st.spinner("正在采集12家银行报价..."):

    rates, errors = load_test_rates()


report = build_quality_report(
    rates,
    errors
)

metrics = calculate_metrics(report)


assert metrics["银行总数"] == 12

assert (
    metrics["采集成功"]
    + metrics["采集失败"]
    == 12
)

assert (
    metrics["报价覆盖"]
    == metrics["采集成功"]
    + metrics["缓存恢复"]
)

assert (
    metrics["严格比价"]
    <= metrics["采集成功"]
)


st.success("核心统计逻辑检查通过")


simulate_failure = st.toggle(
    "模拟中国银行采集失败",
    value=False
)


if simulate_failure:

    from rate_cache import get_cached_rate

    test_rates = [
        dict(rate)
        for rate in rates
        if rate["银行"] != "中国银行"
    ]

    test_errors = dict(errors)

    test_errors["中国银行"] = (
        "模拟网络故障"
    )

    cached = get_cached_rate(
        "中国银行",
        "模拟网络故障"
    )

    if cached is not None:

        test_rates.append(cached)

    st.warning(
        "当前为模拟故障测试模式，"
        "不会向中国银行发送额外请求，"
        "不会写入历史数据库。"
    )

    render_quality_panel(
        test_rates,
        test_errors
    )

else:

    render_quality_panel(
        rates,
        errors
    )
