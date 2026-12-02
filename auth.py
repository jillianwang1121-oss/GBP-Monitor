"""Password gate for Streamlit. Configure with GBP_MONITOR_PASSWORD."""
import hmac
import os
import streamlit as st


def require_login():
    expected = os.getenv("GBP_MONITOR_PASSWORD", "")
    if not expected:
        st.error("管理员尚未配置访问密码（GBP_MONITOR_PASSWORD）。")
        st.stop()
    if st.session_state.get("gbp_authenticated"):
        return
    st.title("GBP Monitor · 汇英通")
    st.caption("请输入访问密码 / Enter access password")
    supplied = st.text_input("密码 / Password", type="password")
    if st.button("登录 / Sign in", type="primary"):
        if hmac.compare_digest(supplied.encode(), expected.encode()):
            st.session_state["gbp_authenticated"] = True
            st.rerun()
        st.error("密码不正确 / Incorrect password")
    st.stop()
