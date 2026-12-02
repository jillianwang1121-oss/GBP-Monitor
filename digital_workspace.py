import streamlit as st
from digital_bank_panel import render_digital_banks


def render_digital_workspace(settings):
    st.caption(f"计划换汇本金：£{settings['amount']:,.2f}")
    render_digital_banks(settings['amount'], settings['is_sell'])
