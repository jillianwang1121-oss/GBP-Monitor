"""Persistent alerts using the same strict eligibility as history."""
import streamlit as st
from comparison_service import build_ranking, STRICT_MODE


def evaluate_target(rates, is_sell, amount, target):
    ranking = build_ranking(rates, is_sell=is_sell, mode=STRICT_MODE)
    if not ranking:
        return None
    best = ranking[0]
    current = float(best['现汇买入价' if is_sell else '现汇卖出价'])
    return dict(bank=best['银行'], current=current,
                reached=current >= target if is_sell else current <= target,
                gap=max(0, target-current if is_sell else current-target),
                target_cny=amount*target)


def render_alert_workspace(rates, errors, settings, updated=None):
    from alert_store import disable_default, list_alerts, upsert_default
    st.info('仅使用严格比价候选；目标保存在共享数据库，由后台采集服务持续检测。')
    if updated is not None:
        st.caption(f'最近银行查询：{updated:%Y-%m-%d %H:%M:%S}（北京时间）')
    is_sell = settings['is_sell']
    direction = 'sell' if is_sell else 'buy'
    persisted = next((item for item in list_alerts() if item['name'] == 'default'), None)
    default_enabled = bool(persisted and persisted['enabled'])
    default_target = float(persisted['target']) if persisted else 8.75
    with st.container(border=True):
        enabled = st.toggle('开启目标汇率监控', value=default_enabled, key='v25_alert_enabled')
        target = st.number_input('目标汇率 CNY/GBP', min_value=0.01, max_value=100.0,
                                 value=default_target, step=0.01, format='%.5f', key=f'v25_target_{direction}')
        st.caption('达到或高于目标时提醒' if is_sell else '达到或低于目标时提醒')
        if not enabled:
            disable_default()
            st.session_state.pop('v25_last_alert', None)
            st.info('监控尚未开启。')
            return
        upsert_default(direction, target, settings['amount'])
        result = evaluate_target([r for r in rates if r['银行'] not in errors], is_sell, settings['amount'], target)
        if result is None:
            st.warning('暂无严格比价候选，不能判断目标是否达到。')
            return
        a,b,c = st.columns(3)
        a.metric('当前候选汇率', f"{result['current']:.5f}")
        b.metric('距离目标', f"{result['gap']:.5f}")
        c.metric('目标未扣费到账' if is_sell else '目标未计费支付', f"¥{result['target_cny']:,.2f}")
        st.caption(f"候选银行：{result['bank']} · 本金 £{settings['amount']:,.2f}")
        signature = (direction, target)
        if result['reached']:
            st.success('目标已达到（参考报价，未计费用）。')
            if st.session_state.get('v25_last_alert') != signature:
                st.toast('目标汇率已达到', icon='🔔')
                st.session_state['v25_last_alert'] = signature
        else:
            st.session_state.pop('v25_last_alert', None)
            st.info('尚未达到目标。')
        persisted = next((item for item in list_alerts() if item['name'] == 'default'), None)
        if persisted and persisted.get('last_triggered_at'):
            st.caption(f"后台最近命中：{persisted['last_triggered_at']} · {persisted.get('last_bank')} · {persisted.get('last_rate')}")
    st.caption('关闭网页后后台仍会检测；V3.0 默认记录命中结果，不包含邮件/短信发送服务。')
