import streamlit as st
def apply_mobile_theme():
    st.markdown('''<style>
[data-testid="stMetricValue"] {font-size: clamp(1.05rem, 2.3vw, 1.85rem); overflow-wrap:anywhere; white-space:normal;}
[data-testid="stMetricLabel"] {white-space:normal;}
@media (max-width: 768px) {
 .block-container {padding: 3.2rem 1rem 1.5rem !important; max-width:100%;}
 [data-testid="stHorizontalBlock"] {flex-wrap:wrap !important; gap:.65rem !important;}
 [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], [data-testid="stHorizontalBlock"] > [data-testid="column"] {flex: 1 1 100% !important; width:100% !important; min-width:0 !important;}
 [data-testid="stSidebar"] {max-width:90vw;}
 [data-testid="stMetricValue"] {font-size:1.5rem !important;}
 .gbp-page-title {font-size:1.7rem !important;}
 [data-testid="stDataFrame"] {max-width:100%;}
 button {min-height:44px;}
}
</style>''',unsafe_allow_html=True)
