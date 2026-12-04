
import streamlit as st

from html import escape


# =====================================
# GBP Monitor V2.6 Design System
# =====================================

COLORS = {
    "primary": "#102B3F",
    "accent": "#087F5B",
    "background": "#F5F7FA",
    "surface": "#FFFFFF",
    "secondary": "#64748B",
    "border": "#E2E8F0",
    "success": "#087F5B",
    "warning": "#D97706",
    "danger": "#DC2626",
    "info": "#2563EB"
}


def apply_theme():

    st.markdown(
        """
<style>

/* ==================================
   1. 全局页面
   ================================== */

.stApp {
    background-color: #F5F7FA;
    color: #102B3F;
    font-family: -apple-system,
                 BlinkMacSystemFont,
                 "Inter",
                 "PingFang SC",
                 "Microsoft YaHei",
                 sans-serif;
}

.block-container {
    max-width: 1500px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    padding-left: 2.5rem;
    padding-right: 2.5rem;
}


/* ==================================
   2. 标题体系
   ================================== */

h1 {
    color: #102B3F !important;
    font-size: 2rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.035em;
}

h2 {
    color: #102B3F !important;
    font-size: 1.45rem !important;
    font-weight: 650 !important;
    letter-spacing: -0.02em;
}

h3 {
    color: #102B3F !important;
    font-size: 1.1rem !important;
    font-weight: 600 !important;
}

[data-testid="stCaptionContainer"] {
    color: #64748B;
}


/* ==================================
   3. 侧边栏
   ================================== */

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #102B3F !important;
}

[data-testid="stSidebar"] hr {
    border-color: #E2E8F0;
}


/* ==================================
   4. 金融指标卡片
   ================================== */

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 18px;
    min-height: 105px;
    box-shadow: 0 2px 5px
                rgba(16, 43, 63, 0.025);
}

[data-testid="stMetricLabel"] {
    color: #64748B;
    font-size: 0.85rem;
    font-weight: 500;
}

[data-testid="stMetricValue"] {
    color: #102B3F;
    font-size: 1.8rem;
    font-weight: 650;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.035em;
}


/* ==================================
   5. 内容容器
   ================================== */

[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border-color: #E2E8F0;
    border-radius: 14px;
}

[data-testid="stExpander"] {
    background: #FFFFFF;
    border-radius: 10px;
}


/* ==================================
   6. 按钮
   ================================== */

.stButton > button,
.stLinkButton > a {
    border-radius: 9px;
    font-weight: 550;
    min-height: 42px;
    transition: all 0.15s ease;
}

.stButton > button:hover {
    border-color: #087F5B;
    color: #087F5B;
}

button[kind="primary"] {
    background-color: #087F5B;
    color: #FFFFFF;
    border-color: #087F5B;
}

button[kind="primary"]:hover {
    background-color: #066649;
    border-color: #066649;
    color: #FFFFFF;
}


/* ==================================
   7. 数据表格
   ================================== */

[data-testid="stDataFrame"] {
    background: #FFFFFF;
    border-radius: 12px;
    overflow: hidden;
}


/* ==================================
   8. 输入组件
   ================================== */

[data-baseweb="input"],
[data-baseweb="select"] > div {
    border-radius: 9px;
}

.stNumberInput input {
    font-variant-numeric: tabular-nums;
}


/* ==================================
   9. 标签页
   ================================== */

.stTabs [data-baseweb="tab-list"] {
    gap: 18px;
}

.stTabs [data-baseweb="tab"] {
    font-weight: 550;
    padding-top: 12px;
    padding-bottom: 12px;
}

.stTabs [aria-selected="true"] {
    color: #087F5B;
}


/* ==================================
   10. 图表
   ================================== */

[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border-radius: 12px;
}


/* ==================================
   11. 品牌组件
   ================================== */

.gbp-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 0 22px 0;
}

.gbp-brand-icon {
    width: 46px;
    height: 46px;
    flex-shrink: 0;
    background: #102B3F;
    color: #FFFFFF;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 28px;
    font-weight: 650;
}

.gbp-brand-name {
    color: #102B3F;
    font-size: 19px;
    font-weight: 700;
    letter-spacing: -0.5px;
}

.gbp-brand-subtitle {
    color: #64748B;
    font-size: 11px;
    margin-top: 3px;
}

.gbp-page-heading {
    margin-bottom: 24px;
}

.gbp-page-eyebrow {
    color: #087F5B;
    font-size: 11px;
    font-weight: 650;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin-bottom: 7px;
}

.gbp-page-title {
    color: #102B3F;
    font-size: 32px;
    font-weight: 700;
    letter-spacing: -1px;
}

.gbp-page-description {
    color: #64748B;
    font-size: 14px;
    margin-top: 7px;
    line-height: 1.6;
}

.gbp-footer {
    color: #64748B;
    font-size: 12px;
    text-align: center;
    padding: 24px 0;
    border-top: 1px solid #E2E8F0;
    margin-top: 32px;
}


/* ==================================
   12. 窄屏基础适配
   ================================== */

@media (max-width: 768px) {

    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
        padding-top: 2rem;
    }

    .gbp-page-title {
        font-size: 25px;
    }

    [data-testid="stMetricValue"] {
        font-size: 1.4rem;
    }

    [data-testid="stMetric"] {
        padding: 12px;
    }
}

/* ==================================
   V2.6 Navigation Refinement
   ================================== */

[data-testid="stSidebar"] {
    width: 280px;
    min-width: 280px;
}

[data-testid="stSidebar"] .gbp-brand {
    padding-top: 0;
    padding-bottom: 14px;
}

[data-testid="stSidebar"] [data-testid="stMetric"] {
    padding: 10px;
    min-height: 65px;
    box-shadow: none;
    border-radius: 9px;
}

[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    font-size: 1.35rem;
}

[data-testid="stSidebar"] [data-testid="stMetricLabel"] {
    font-size: 0.75rem;
}

[data-testid="stSidebar"] hr {
    margin-top: 1rem;
    margin-bottom: 1rem;
}

[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    font-size: 0.75rem;
}

[data-testid="stHeader"] {
    background: rgba(245, 247, 250, 0.95);
}

@media (max-width: 768px) {
    [data-testid="stSidebar"] {
        width: 280px;
        min-width: 0;
    }
}

/* ==================================
   V2.6 Market Overview Refinement
   ================================== */

/* 提升辅助文字可读性 */

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    color: #64748B !important;
    font-size: 0.85rem;
    line-height: 1.5;
}

/* 英文页面标题 */

.gbp-page-eyebrow {
    color: #087F5B !important;
    font-weight: 600;
    letter-spacing: 1.5px;
}

/* 独立内容卡片 */

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF;
    border-radius: 12px;
}

/* 减少页面顶部留白 */

.block-container {
    padding-top: 2rem !important;
}

/* 减少侧边栏顶部留白 */

[data-testid="stSidebarUserContent"] {
    padding-top: 1.5rem !important;
}

/* 统一表格视觉效果 */

[data-testid="stDataFrame"] {
    border-radius: 8px;
    overflow: hidden;
}

/* 减少页面分割线留白 */

hr {
    margin-top: 1.25rem !important;
    margin-bottom: 1.25rem !important;
}

</style>
        """,
        unsafe_allow_html=True
    )




# =====================================
# 品牌Logo
# =====================================

def render_brand():

    st.markdown(
        """
<div class="gbp-brand">
    <div class="gbp-brand-icon">£</div>
    <div>
        <div class="gbp-brand-name">
            GBP Monitor
        </div>
        <div class="gbp-brand-subtitle">
            汇英通 · FX Intelligence
        </div>
    </div>
</div>
        """,
        unsafe_allow_html=True
    )


# =====================================
# 统一页面标题
# =====================================


def render_page_header(
    title,
    subtitle,
    description=""
):

    html = (
        '<div class="gbp-page-heading">'
        f'<div class="gbp-page-eyebrow">{escape(str(subtitle))}</div>'
        f'<div class="gbp-page-title">{escape(str(title))}</div>'
        f'<div class="gbp-page-description">{escape(str(description))}</div>'
        '</div>'
    )

    st.markdown(
        html,
        unsafe_allow_html=True
    )


def render_footer():

    st.markdown(
        """
<div class="gbp-footer">
    GBP Monitor · 汇英通 V3.0
    <br>
    FX Intelligence & Cost Decisions
    <br><br>
    公开报价及成本估算仅供参考，
    实际成交价格以金融机构为准。
</div>
        """,
        unsafe_allow_html=True
    )
