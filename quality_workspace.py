import streamlit as st
from quality_panel import render_quality_panel


def render_quality_workspace(rates, errors, settings, updated=None):
    if updated is not None:
        st.caption(f'最近银行查询：{updated:%Y-%m-%d %H:%M:%S}（北京时间）')
    st.info('采集成功不等于报价实时。缓存仅供参考，数字金融独立监控。')
    render_quality_panel(rates, errors)
