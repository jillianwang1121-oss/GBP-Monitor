
import streamlit as st

from datetime import datetime
from zoneinfo import ZoneInfo

from digital_bank_collectors import (
    get_digital_rates,
    MONZO_URL,
    REVOLUT_FX_URL,
    REVOLUT_TRANSFER_URL
)

from digital_rate_cache import (
    CACHE_PATH,
    MAX_CACHE_HOURS,
    get_cached_rates,
    merge_digital_rates,
    prepare_display_rates
)


CHINA_TZ = ZoneInfo("Asia/Shanghai")


# ============================
# 初始化数字金融会话
# ============================

def initialize_digital_session(
    cache_path
):

    if "digital_rates" not in st.session_state:

        st.session_state.digital_rates = (
            get_cached_rates(cache_path)
        )

    if "digital_errors" not in st.session_state:

        st.session_state.digital_errors = []

    if "digital_updated" not in st.session_state:

        st.session_state.digital_updated = None

    if "digital_recovered" not in st.session_state:

        st.session_state.digital_recovered = []


# ============================
# 手动刷新报价
# ============================

def refresh_digital_quotes(
    collector,
    cache_path
):

    try:

        rates, errors = collector()

    except Exception as error:

        rates = []

        errors = [{
            "平台": "Revolut",
            "错误": str(error)
        }]

    merged, errors, recovered = (
        merge_digital_rates(
            rates,
            errors,
            cache_path
        )
    )

    st.session_state.digital_rates = merged

    st.session_state.digital_errors = errors

    st.session_state.digital_recovered = (
        recovered
    )

    st.session_state.digital_updated = (
        datetime.now(CHINA_TZ).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )


# ============================
# 展示单个数字金融报价
# ============================

def render_digital_quote(
    rate,
    amount,
    is_sell
):

    fx = float(
        rate["参考汇率"]
    )

    is_cached = rate.get(
        "是否缓存",
        False
    )

    st.markdown(
        "**" + rate["报价类型"] + "**"
    )

    if is_cached:

        st.warning(
            "历史缓存参考报价"
        )

        st.caption(
            "缓存时长："
            f"{rate['缓存时长小时']:.2f}小时"
        )

    else:

        st.success(
            "最近一次手动采集成功"
        )

    st.metric(
        "GBP/CNY 参考汇率",
        f"{fx:.5f}"
    )

    if is_sell:

        st.metric(
            "历史报价情景估算（未扣费用）"
            if is_cached
            else "预计兑换金额（未扣费用）",
            f"¥{amount * fx:,.2f}"
        )

    else:

        st.caption(
            "当前报价仅支持 GBP → CNY，"
            "不用于反向购汇计算。"
        )

    fee = rate.get(
        "页面示例费用GBP"
    )

    if fee is not None:

        st.caption(
            f"官网页面示例费用：£{float(fee):.2f}"
        )

        st.caption(
            "示例费用对应金额及账户套餐尚未确认，"
            "不计入当前换汇金额计算。"
        )

    else:

        st.caption(
            "实际手续费：待查询"
        )

    st.caption(
        "原始采集时间："
        + str(rate.get("采集时间"))
        + "（北京时间）"
    )

    st.caption(
        f"采集距今："
        f"{rate['采集距今分钟']:.1f}分钟"
    )

    st.caption(
        "报价发布时间：未公开"
    )

    st.caption(
        "采集时间不等于报价发布时间。"
    )

    st.divider()


# ============================
# 数字金融主面板
# ============================

@st.fragment
def render_digital_banks(
    amount,
    is_sell,
    collector=None,
    cache_path=CACHE_PATH
):

    if collector is None:

        collector = get_digital_rates

    initialize_digital_session(
        cache_path
    )

    st.divider()

    st.header(
        "💳 数字金融与跨境换汇"
    )

    st.caption(
        "Digital Banking & International Transfers"
    )

    st.info(
        "数字金融平台独立展示，"
        "不参与传统银行排行榜、"
        "历史记录、成本比较及汇率提醒。"
    )

    if st.button(
        "🔄 刷新 Revolut 参考汇率",
        key="refresh_digital_rates"
    ):

        with st.spinner(
            "正在查询Revolut官方报价..."
        ):

            refresh_digital_quotes(
                collector,
                cache_path
            )

    original_rates = (
        st.session_state.digital_rates
    )

    rates = prepare_display_rates(
        original_rates
    )

    errors = (
        st.session_state.digital_errors
    )

    updated = (
        st.session_state.digital_updated
    )

    expired_count = (
        len(original_rates)
        - len(rates)
    )

    live_count = sum(
        not rate.get("是否缓存", False)
        for rate in rates
    )

    cached_count = sum(
        rate.get("是否缓存", False)
        for rate in rates
    )

    if updated:

        st.caption(
            "最近手动查询完成时间："
            + updated
            + "（北京时间）"
        )

    elif rates:

        st.caption(
            "已从本地文件恢复历史缓存，"
            "尚未进行本次会话的手动查询。"
        )

    st.caption(
        "Revolut不会随传统银行自动刷新，"
        "请手动查询最新参考报价。"
    )

    a, b, c = st.columns(3)

    a.metric(
        "最近查询有效报价",
        live_count
    )

    b.metric(
        "有效缓存报价",
        cached_count
    )

    c.metric(
        "查询异常记录",
        len(errors)
    )

    if cached_count:

        st.warning(
            f"当前展示{cached_count}条历史缓存报价，"
            "不代表当前可成交汇率。"
        )

    if expired_count:

        st.warning(
            f"{expired_count}条报价已失效"
            "或超过缓存保留上限，"
            "请重新查询。"
        )

    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            st.subheader("Revolut")

            st.caption(
                "货币兑换与跨境汇款"
            )

            if not rates:

                st.warning(
                    "暂无有效参考报价，"
                    "请点击上方刷新按钮。"
                )

            for rate in rates:

                render_digital_quote(
                    rate,
                    amount,
                    is_sell
                )

            st.caption(
                "实际费用取决于账户套餐、"
                "换汇额度、交易时间及汇款方式。"
            )

            st.link_button(
                "查看官方换汇报价",
                REVOLUT_FX_URL
            )

            st.link_button(
                "查看中国汇款报价",
                REVOLUT_TRANSFER_URL
            )

    with col2:

        with st.container(border=True):

            st.subheader("Monzo")

            st.caption("英国数字银行")

            st.warning(
                "暂不支持自动获取人民币报价"
            )

            st.markdown(
                "可通过官方货币转换器"
                "查询市场参考汇率。"
            )

            st.link_button(
                "查看官方汇率转换器",
                MONZO_URL
            )

    if errors:

        with st.expander(
            "数字金融数据源异常",
            expanded=True
        ):

            for error in errors:

                st.warning(
                    f"{error.get('平台', '未知平台')}："
                    f"{error.get('错误', '未知异常')}"
                )

    with st.expander(
        "数字金融缓存规则"
    ):

        st.markdown(f"""
- 缓存保留上限：{MAX_CACHE_HOURS}小时。
- 货币兑换与跨境汇款报价分别保存。
- 新报价通过基础检查后才写入缓存。
- 采集失败时恢复仍然有效的历史缓存。
- 缓存恢复不会修改原始采集时间。
- 缓存报价不参与银行排行榜和提醒。
- 缓存保留时间不代表实际报价有效期。
        """)

    st.caption(
        "所有计算结果仅供参考，"
        "实际成交汇率及费用以官方App为准。"
    )
