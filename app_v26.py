
import streamlit as st

from datetime import datetime
from zoneinfo import ZoneInfo
from time import perf_counter

from ui_theme import (
    apply_theme,
    render_page_header,
    render_footer
)

from ui_navigation import PAGE_INFO, PAGES
from navigation_v26 import render_sidebar, EN
from mobile_theme import apply_mobile_theme
from english_workspace import render_english

from market_overview import (
    render_market_overview
)

from bank_comparison import (
    render_bank_comparison
)

from cost_workspace import (
    render_cost_workspace
)

from rates_service import (
    get_live_rates
)

from database import (
    save_rates, init_db
)
from history_workspace import render_history_workspace
from quality_workspace import render_quality_workspace
from digital_workspace import render_digital_workspace
from alert_workspace import render_alert_workspace

from comparison_service import (
    select_history_rates
)


# =====================================
# 1. 页面基础配置
# =====================================

st.set_page_config(
    page_title="GBP Monitor | 汇英通",
    page_icon="💷",
    layout="wide",
    initial_sidebar_state="auto"
)

CHINA_TZ = ZoneInfo(
    "Asia/Shanghai"
)

REFRESH_INTERVAL = 60

apply_theme()
apply_mobile_theme()
init_db()


# =====================================
# 2. 共享银行数据
# =====================================

@st.cache_data(
    ttl=REFRESH_INTERVAL,
    show_spinner=False
)
def load_bank_data():

    started = perf_counter()

    rates, errors = get_live_rates()

    database_error = None

    history_rates = select_history_rates(
        rates
    )

    if history_rates:

        try:

            save_rates(history_rates)

        except Exception as error:

            database_error = str(error)

    updated = datetime.now(
        CHINA_TZ
    )

    duration = round(
        perf_counter() - started,
        2
    )

    return {
        "rates": rates,
        "errors": errors,
        "updated": updated,
        "duration": duration,
        "database_error": database_error
    }


# =====================================
# 3. 公共导航及设置
# =====================================

settings = render_sidebar()

page = settings["page"]

page_info = PAGE_INFO[page]


# =====================================
# 4. 保存当前数据快照
# =====================================

if "v25_bank_snapshot" not in st.session_state:

    st.session_state.v25_bank_snapshot = None

if settings["refresh_requested"]:

    load_bank_data.clear()

    with st.spinner(
        "正在刷新银行官方报价..." if settings["lang"]=="zh" else "Refreshing bank quotes…"
    ):

        st.session_state.v25_bank_snapshot = (
            load_bank_data()
        )


# =====================================
# 5. 统一页面标题
# =====================================

render_page_header(
    title=EN[PAGES.index(page)] if settings["lang"] == "en" else page,
    subtitle=page_info["subtitle"],
    description="" if settings["lang"] == "en" else page_info["description"]
)


# =====================================
# 6. 市场概览自动刷新区域
# =====================================

@st.fragment(
    run_every=(
        REFRESH_INTERVAL
        if settings["auto_refresh"]
        else None
    )
)
def market_workspace():

    snapshot = (
        st.session_state.v25_bank_snapshot
    )

    should_refresh = snapshot is None

    if (
        snapshot is not None
        and settings["auto_refresh"]
    ):

        age = (
            datetime.now(CHINA_TZ)
            - snapshot["updated"]
        ).total_seconds()

        if age >= REFRESH_INTERVAL:

            should_refresh = True

    if should_refresh:

        with st.spinner(
            "正在获取银行官方报价..." if settings["lang"]=="zh" else "Fetching bank quotes…"
        ):

            snapshot = load_bank_data()

            st.session_state.v25_bank_snapshot = (
                snapshot
            )

    rates = snapshot["rates"]

    errors = snapshot["errors"]

    updated = snapshot["updated"]

    st.caption(
        (f"本轮查询及处理耗时：{snapshot['duration']:.2f} 秒" if settings["lang"]=="zh" else f"Collection duration: {snapshot['duration']:.2f} s")
    )

    if snapshot["database_error"]:

        st.warning(
            "历史数据库写入异常："
            + snapshot["database_error"]
        )


    if settings["lang"] == "en":
        render_english(page,rates,errors,settings)
        return

    if page == "市场概览":

        render_market_overview(
            rates=rates,
            errors=errors,
            settings=settings,
            updated=updated
        )

    elif page == "银行比价":

        render_bank_comparison(
            rates=rates,
            errors=errors,
            settings=settings,
            updated=updated
        )

    elif page == "换汇计算":

        render_cost_workspace(
            rates=rates,
            errors=errors,
            settings=settings,
            updated=updated
        )




    elif page == "数据监控":
        render_quality_workspace(rates, errors, settings, updated)

    elif page == "汇率提醒":
        render_alert_workspace(rates, errors, settings, updated)


# 七大页面路由：历史与数字金融不主动触发银行采集
if page in ["市场概览", "银行比价", "换汇计算", "数据监控", "汇率提醒"]:
    market_workspace()
elif page == "历史趋势":
    if settings["lang"] == "en": render_english(page,[],{},settings)
    else: render_history_workspace(settings)
elif page == "数字金融":
    if settings["lang"] == "en": render_english(page,[],{},settings)
    else: render_digital_workspace(settings)

if settings["lang"] == "en":
    st.caption("GBP Monitor V2.6 · Reference quotes and estimates only. Actual transaction terms may differ.")
else:
    render_footer()
