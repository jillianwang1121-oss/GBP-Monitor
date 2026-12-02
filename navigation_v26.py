import streamlit as st
from preferences import normalize_preferences
from ui_navigation import PAGES,PAGE_INFO
from comparison_service import STRICT_MODE,REFERENCE_MODE
EN=['Market overview','Bank comparison','FX cost calculator','Historical trends','Data quality','Digital banking','Rate alerts']
def render_sidebar():
    p=normalize_preferences(st.query_params)
    with st.sidebar:
        st.title('£ GBP Monitor')
        lang=st.radio('Language / 语言',['zh','en'],index=['zh','en'].index(p['lang']),format_func=lambda x:'简体中文' if x=='zh' else 'English',horizontal=True,key='v26_lang')
        en=lang=='en'
        def t(zh,eng): return eng if en else zh
        page=st.selectbox(t('功能导航','Workspace'),list(range(7)),index=int(p['page']),format_func=lambda i:EN[i] if en else PAGES[i],key='v26_page')
        with st.expander(t('换汇设置','Exchange settings'),expanded=True):
            direction=st.radio(t('换汇方向','Direction'),['sell','buy'],index=['sell','buy'].index(p['direction']),format_func=lambda x:'GBP → CNY' if x=='sell' else 'CNY → GBP',key='v26_direction')
            amount=st.number_input(t('换汇本金 GBP','Amount in GBP'),min_value=1.0,max_value=1e9,value=p['amount'],step=100.0,key='v26_amount')
            mode=st.radio(t('比价模式','Comparison mode'),['reference','strict'],index=['reference','strict'].index(p['mode']),format_func=lambda x:t('参考比价模式','Reference quotes') if x=='reference' else t('严格比价模式','Strict quotes'),key='v26_mode')
            auto=st.toggle(t('自动刷新','Auto refresh'),value=p['auto']=='1',key='v26_auto')
            refresh=st.button(t('刷新银行报价','Refresh bank quotes'),type='primary',width='stretch')
        st.caption(t('12家银行 · 2家数字平台','12 banks · 2 digital platforms'))
        st.caption('V3.0.0 · '+t('读取后台共享快照','Background shared snapshot'))
        st.caption(t('偏好保存在当前网址；分享链接会分享这些设置。','Preferences are stored in this URL; sharing it shares these settings.'))
    desired=dict(lang=lang,page=str(page),direction=direction,amount=str(amount),mode=mode,auto=str(int(auto)))
    for k,v in desired.items():
        if st.query_params.get(k)!=v: st.query_params[k]=v
    return dict(page=PAGES[page],lang=lang,amount=amount,is_sell=direction=='sell',direction=direction,comparison_mode=STRICT_MODE if mode=='strict' else REFERENCE_MODE,auto_refresh=auto,refresh_requested=refresh,rate_col='现汇买入价' if direction=='sell' else '现汇卖出价')
